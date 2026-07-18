from __future__ import annotations

import argparse
import sys

from music_cli.auth import (
    AuthenticationError,
    authenticate,
    save_client_id,
)
from music_cli.config import (
    ConfigError,
    clear_default_device,
    get_default_device,
    set_default_device,
)
from music_cli.spotify import (
    SpotifyError,
    find_device,
    find_music,
    get_devices,
    get_playback_state,
    next_track,
    pause_playback,
    play_album,
    play_artist,
    play_playlist,
    play_track,
    previous_track,
    resume_playback,
    set_volume,
)


def add_device_argument(
    parser: argparse.ArgumentParser,
) -> None:
    parser.add_argument(
        "--device",
        help="Spotify device name to target.",
    )


def add_query_command(
    subparsers,
    name: str,
    help_text: str,
) -> None:
    command_parser = subparsers.add_parser(
        name,
        help=help_text,
    )

    command_parser.add_argument(
        "query",
        help="Spotify search query.",
    )

    add_device_argument(command_parser)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="music",
        description="Local Spotify command-line controller.",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    auth_parser = subparsers.add_parser(
        "auth",
        help="Authenticate with Spotify.",
    )

    auth_parser.add_argument(
        "--client-id",
        help="Save your Spotify application Client ID.",
    )

    subparsers.add_parser(
        "devices",
        help="List available Spotify playback devices.",
    )

    device_parser = subparsers.add_parser(
        "device",
        help="Manage the default playback device.",
    )

    device_subparsers = device_parser.add_subparsers(
        dest="device_command",
        required=True,
    )

    device_set = device_subparsers.add_parser(
        "set",
        help="Set the default playback device.",
    )

    device_set.add_argument(
        "name",
        help="Spotify device name.",
    )

    device_subparsers.add_parser(
        "show",
        help="Show the default playback device.",
    )

    device_subparsers.add_parser(
        "clear",
        help="Clear the default playback device.",
    )

    add_query_command(
        subparsers,
        "play",
        "Search for and play a track.",
    )

    add_query_command(
        subparsers,
        "playlist",
        "Search for and play a playlist.",
    )

    add_query_command(
        subparsers,
        "find",
        "Find music for a natural-language request.",
    )

    add_query_command(
        subparsers,
        "album",
        "Search for and play an album.",
    )

    add_query_command(
        subparsers,
        "artist",
        "Search for and play an artist.",
    )

    pause_parser = subparsers.add_parser(
        "pause",
        help="Pause playback.",
    )
    add_device_argument(pause_parser)

    resume_parser = subparsers.add_parser(
        "resume",
        help="Resume playback.",
    )
    add_device_argument(resume_parser)

    next_parser = subparsers.add_parser(
        "next",
        help="Skip to the next track.",
    )
    add_device_argument(next_parser)

    previous_parser = subparsers.add_parser(
        "previous",
        aliases=["prev"],
        help="Skip to the previous track.",
    )
    add_device_argument(previous_parser)

    volume_parser = subparsers.add_parser(
        "volume",
        help="Set playback volume.",
    )

    volume_parser.add_argument(
        "percent",
        type=int,
        help="Volume percentage from 0 to 100.",
    )

    add_device_argument(volume_parser)

    subparsers.add_parser(
        "status",
        help="Show current Spotify playback state.",
    )

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        if args.command == "auth":
            if args.client_id:
                save_client_id(args.client_id)
                print("Spotify Client ID saved.")

            authenticate()
            print()
            print("Spotify authentication successful.")
            return 0

        if args.command == "devices":
            devices = get_devices()

            if not devices:
                print(
                    "No Spotify playback devices are currently available."
                )
                return 0

            default_device = get_default_device()

            for device in devices:
                active = "*" if device.get("is_active") else " "
                default = (
                    " default"
                    if default_device
                    and device.get("name") == default_device
                    else ""
                )

                name = device.get("name") or "Unknown device"
                device_type = device.get("type") or "Unknown"
                volume = device.get("volume_percent")

                volume_text = (
                    f"{volume}%"
                    if volume is not None
                    else "unknown"
                )

                print(
                    f"{active} {name} "
                    f"[{device_type}] "
                    f"volume={volume_text}"
                    f"{default}"
                )

            return 0

        if args.command == "device":
            if args.device_command == "set":
                device = find_device(args.name)

                if not device:
                    raise SpotifyError(
                        f'Spotify device "{args.name}" '
                        "is not currently available."
                    )

                set_default_device(
                    str(device["name"])
                )

                print(
                    f'Default device set to '
                    f'{device["name"]}.'
                )
                return 0

            if args.device_command == "show":
                device = get_default_device()

                if device:
                    print(
                        f"Default device: {device}"
                    )
                else:
                    print(
                        "No default device configured."
                    )

                return 0

            if args.device_command == "clear":
                clear_default_device()
                print("Default device cleared.")
                return 0

        if args.command == "play":
            track = play_track(
                query=args.query,
                device_name=args.device,
            )

            artists = ", ".join(
                artist.get("name", "Unknown")
                for artist in track.get("artists", [])
            )

            print(
                f'Playing track: '
                f'{track.get("name", "Unknown")} '
                f'— {artists}'
            )
            return 0

        if args.command == "playlist":
            playlist = play_playlist(
                query=args.query,
                device_name=args.device,
            )

            owner = (
                playlist.get("owner", {})
                .get("display_name")
                or "Unknown"
            )

            print(
                f'Playing playlist: '
                f'{playlist.get("name", "Unknown")} '
                f'— {owner}'
            )
            return 0

        if args.command == "find":
            playlist = find_music(
                query=args.query,
                device_name=args.device,
            )

            owner = (
                playlist.get("owner", {})
                .get("display_name")
                or "Unknown"
            )

            print(
                f'Found and playing: '
                f'{playlist.get("name", "Unknown")} '
                f'— {owner}'
            )
            return 0

        if args.command == "album":
            album = play_album(
                query=args.query,
                device_name=args.device,
            )

            artists = ", ".join(
                artist.get("name", "Unknown")
                for artist in album.get("artists", [])
            )

            print(
                f'Playing album: '
                f'{album.get("name", "Unknown")} '
                f'— {artists}'
            )
            return 0

        if args.command == "artist":
            artist = play_artist(
                query=args.query,
                device_name=args.device,
            )

            print(
                f'Playing artist: '
                f'{artist.get("name", "Unknown")}'
            )
            return 0

        if args.command == "pause":
            pause_playback(args.device)
            print("Playback paused.")
            return 0

        if args.command == "resume":
            resume_playback(args.device)
            print("Playback resumed.")
            return 0

        if args.command == "next":
            next_track(args.device)
            print("Skipped to next track.")
            return 0

        if args.command in ("previous", "prev"):
            previous_track(args.device)
            print("Skipped to previous track.")
            return 0

        if args.command == "volume":
            set_volume(
                volume_percent=args.percent,
                device_name=args.device,
            )

            print(
                f"Volume set to {args.percent}%."
            )
            return 0

        if args.command == "status":
            state = get_playback_state()

            if not state:
                print(
                    "No active Spotify playback session."
                )
                return 0

            device = state.get("device") or {}
            item = state.get("item") or {}

            artists = ", ".join(
                artist.get("name", "Unknown")
                for artist in item.get("artists", [])
            )

            playing = (
                "playing"
                if state.get("is_playing")
                else "paused"
            )

            print(f"Status: {playing}")

            if item:
                print(
                    f'Track: {item.get("name", "Unknown")}'
                )

                if artists:
                    print(f"Artist: {artists}")

            print(
                f'Device: {device.get("name", "Unknown")}'
            )

            return 0

    except (
        AuthenticationError,
        ConfigError,
        SpotifyError,
    ) as exc:
        print(
            f"error: {exc}",
            file=sys.stderr,
        )
        return 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
