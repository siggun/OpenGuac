"""CLI interface for OpenClaw."""

from __future__ import annotations

import logging
import sys

import click
from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.table import Table

from openclaw.config import load_config
from openclaw.models import Cuisine, Difficulty

console = Console()


def setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(rich_tracebacks=True, console=console)],
    )


@click.group()
@click.option("-v", "--verbose", is_flag=True, help="Enable debug logging")
def cli(verbose: bool) -> None:
    """OpenClaw - Autonomous recipe video bot for TikTok & YouTube Shorts."""
    setup_logging(verbose)


@cli.command()
@click.option("--cuisine", type=click.Choice([c.value for c in Cuisine], case_sensitive=False), default=None)
@click.option("--difficulty", type=click.Choice([d.value for d in Difficulty], case_sensitive=False), default=None)
@click.option("--no-publish", is_flag=True, help="Generate video without publishing")
@click.option("--platform", multiple=True, type=click.Choice(["youtube", "tiktok"]), help="Platforms to publish to")
def generate(cuisine: str | None, difficulty: str | None, no_publish: bool, platform: tuple[str, ...]) -> None:
    """Generate a recipe video and optionally publish it."""
    from openclaw.pipeline import Pipeline

    config = load_config()
    pipeline = Pipeline(config)

    cuisine_enum = Cuisine(cuisine) if cuisine else None
    difficulty_enum = Difficulty(difficulty) if difficulty else None
    platforms = list(platform) if platform else None

    console.print(Panel.fit(
        "[bold green]OpenClaw[/] - Recipe Video Generator",
        subtitle="Generating your recipe video...",
    ))

    run = pipeline.run(
        cuisine=cuisine_enum,
        difficulty=difficulty_enum,
        publish=not no_publish,
        platforms=platforms,
    )

    if run.error:
        console.print(f"\n[bold red]Pipeline failed:[/] {run.error}")
        sys.exit(1)

    # Show results
    console.print(f"\n[bold green]Video generated successfully![/]")
    if run.assets and run.assets.video:
        console.print(f"  Video: {run.assets.video}")
    if run.assets and run.assets.recipe:
        console.print(f"  Recipe: {run.assets.recipe.title}")

    if run.publish_results:
        table = Table(title="Publish Results")
        table.add_column("Platform")
        table.add_column("Status")
        table.add_column("URL / Error")

        for result in run.publish_results:
            status = "[green]Success" if result.success else "[red]Failed"
            detail = result.url or result.error or ""
            table.add_row(result.platform, status, detail)

        console.print(table)


@cli.command()
@click.option("--cuisine", type=click.Choice([c.value for c in Cuisine], case_sensitive=False), default=None)
@click.option("--difficulty", type=click.Choice([d.value for d in Difficulty], case_sensitive=False), default=None)
def preview(cuisine: str | None, difficulty: str | None) -> None:
    """Generate a recipe (text only) to preview before making a video."""
    from openclaw.generators.recipe import RecipeGenerator

    config = load_config()
    gen = RecipeGenerator(config.ollama)

    cuisine_enum = Cuisine(cuisine) if cuisine else None
    difficulty_enum = Difficulty(difficulty) if difficulty else None

    console.print("[bold]Generating recipe preview...[/]\n")
    recipe = gen.generate(cuisine=cuisine_enum, difficulty=difficulty_enum)

    console.print(Panel.fit(f"[bold]{recipe.title}[/]", subtitle=f"{recipe.cuisine.value} | {recipe.difficulty.value}"))
    console.print(f"\n[bold]Hook:[/] {recipe.hook}")
    console.print(f"\n[bold]Ingredients:[/]")
    for ing in recipe.ingredients:
        note = f" ({ing.notes})" if ing.notes else ""
        console.print(f"  - {ing.amount} {ing.unit} {ing.name}{note}")

    console.print(f"\n[bold]Steps:[/]")
    for step in recipe.steps:
        console.print(f"  {step.order}. {step.instruction} ({step.duration_seconds}s)")
        console.print(f"     [dim]Voiceover: {step.voiceover}[/]")

    console.print(f"\n[bold]Outro:[/] {recipe.outro}")
    console.print(f"[bold]Tags:[/] {', '.join(recipe.tags)}")


@cli.command()
def schedule() -> None:
    """Start the automated scheduler."""
    from openclaw.scheduler import Scheduler

    config = load_config()
    config.scheduler.enabled = True

    console.print(Panel.fit(
        "[bold green]OpenClaw Scheduler[/]",
        subtitle=f"Schedule: {config.scheduler.cron_expression}",
    ))

    scheduler = Scheduler(config)
    scheduler.start()


@cli.command()
def status() -> None:
    """Show system status and configuration."""
    config = load_config()

    table = Table(title="OpenClaw Configuration")
    table.add_column("Setting", style="bold")
    table.add_column("Value")

    table.add_row("Ollama Host", config.ollama.host)
    table.add_row("Ollama Model", config.ollama.model)
    table.add_row("SD Model", config.image_gen.model_id)
    table.add_row("SD Device", config.image_gen.device)
    table.add_row("TTS Model", config.tts.model_name)
    table.add_row("Video Size", f"{config.video.width}x{config.video.height}")
    table.add_row("Max Duration", f"{config.video.max_duration}s")
    table.add_row("Output Dir", str(config.output_dir))

    yt_status = "[green]Configured" if config.youtube.client_id else "[red]Not configured"
    tt_status = "[green]Configured" if config.tiktok.access_token else "[red]Not configured"
    table.add_row("YouTube", yt_status)
    table.add_row("TikTok", tt_status)

    sched_status = "[green]Enabled" if config.scheduler.enabled else "[yellow]Disabled"
    table.add_row("Scheduler", sched_status)
    table.add_row("Schedule", config.scheduler.cron_expression)
    table.add_row("Posts/Day", str(config.scheduler.posts_per_day))

    console.print(table)

    # Check dependencies
    console.print("\n[bold]Dependency Check:[/]")
    _check_dependency("ollama", "Ollama (LLM)")
    _check_dependency("diffusers", "Diffusers (Stable Diffusion)")
    _check_dependency("TTS", "Coqui TTS")
    _check_dependency("whisper", "Whisper")
    _check_dependency("moviepy", "MoviePy")


def _check_dependency(module: str, name: str) -> None:
    try:
        __import__(module)
        console.print(f"  [green]✓[/] {name}")
    except ImportError:
        console.print(f"  [red]✗[/] {name} [dim](not installed)[/]")


@cli.command()
@click.argument("video_path", type=click.Path(exists=True))
@click.option("--platform", multiple=True, type=click.Choice(["youtube", "tiktok"]), required=True)
@click.option("--title", required=True, help="Video title")
@click.option("--description", default="", help="Video description")
@click.option("--dry-run", is_flag=True, help="Validate without actually uploading")
def publish(video_path: str, platform: tuple[str, ...], title: str, description: str, dry_run: bool) -> None:
    """Publish an existing video to platforms."""
    from pathlib import Path

    from openclaw.models import VideoMetadata
    from openclaw.publishers.tiktok import TikTokPublisher
    from openclaw.publishers.youtube import YouTubePublisher

    config = load_config()
    video = Path(video_path)

    metadata = VideoMetadata(
        title=title,
        description=description,
        hashtags=["recipe", "cooking", "food", "fyp"],
        tags=["recipe", "cooking", "food"],
    )

    if dry_run:
        console.print("[bold yellow]Dry run mode[/] - not actually uploading")
        console.print(f"  Video: {video}")
        console.print(f"  Title: {metadata.title}")
        console.print(f"  Platforms: {', '.join(platform)}")
        console.print(f"  File size: {video.stat().st_size / 1024 / 1024:.1f} MB")
        return

    for plat in platform:
        if plat == "youtube":
            result = YouTubePublisher(config.youtube).upload(video, metadata)
        else:
            result = TikTokPublisher(config.tiktok).upload(video, metadata)

        if result.success:
            console.print(f"[green]✓[/] Published to {result.platform}: {result.url or result.video_id}")
        else:
            console.print(f"[red]✗[/] {result.platform}: {result.error}")


if __name__ == "__main__":
    cli()
