# Spotify Playback CLI

A standalone Python command-line interface for controlling Spotify playback.

## Features

- Authenticate with Spotify using OAuth Authorization Code with PKCE
- List available Spotify playback devices
- Set a default playback device
- Search for and play tracks, playlists, albums, and artists
- Find playlists from natural-language requests
- Pause and resume playback
- Skip forward and backward
- Set playback volume
- Show current playback status

## Requirements

- Python 3.11 or newer
- A Spotify account
- A Spotify developer application
- An active Spotify playback device for playback commands

## Installation

Create and activate a virtual environment:

    python3 -m venv .venv
    source .venv/bin/activate

Install the project:

    python -m pip install .

For development:

    python -m pip install -e .

## Spotify Developer Application Setup

Create your own application in the Spotify Developer Dashboard.

Configure this redirect URI:

    http://127.0.0.1:8888/callback

The CLI uses OAuth Authorization Code with PKCE and does not require a client secret.

The redirect URI configured for your Spotify application must exactly match the redirect URI used by the CLI.

## Authentication

Save your Spotify application Client ID locally and authenticate:

    music auth --client-id YOUR_SPOTIFY_CLIENT_ID

Alternatively, provide the Client ID through the environment:

    export SPOTIFY_CLIENT_ID=YOUR_SPOTIFY_CLIENT_ID
    music auth

The included `.env.example` is only a template. The CLI does not automatically load `.env` files.

## Local Configuration

Configuration is stored by default under:

    ~/.config/spotify-playback-cli/

If `XDG_CONFIG_HOME` is set, that location is used instead.

The CLI may create:

    config.json
    token.json
    settings.json

These files can contain account-specific configuration, OAuth credentials, or personal device names. They must never be committed to source control.

## Usage

Show available commands:

    music --help

List playback devices:

    music devices

Set a default playback device:

    music device set "Living Room Speaker"

Show the default device:

    music device show

Clear the default device:

    music device clear

Play a track:

    music play "Never Gonna Give You Up"

Play a playlist:

    music playlist "Discover Weekly"

Play an album:

    music album "Random Access Memories"

Play an artist:

    music artist "Daft Punk"

Target a specific device:

    music play "Never Gonna Give You Up" --device "Living Room Speaker"

Pause and resume playback:

    music pause
    music resume

Skip tracks:

    music next
    music previous

Set volume:

    music volume 50

Show playback status:

    music status

## Authentication Security

The CLI uses PKCE instead of embedding a Spotify client secret.

OAuth access and refresh tokens are stored only in the user's local configuration directory and are not part of the source repository.

Do not copy `token.json`, application credentials, personal configuration files, or OAuth callback URLs containing authorization codes into public bug reports or issues.

## Testing

Run the test suite:

    PYTHONPATH=src python -m unittest discover -s tests -v

Run a compile check:

    python -m compileall -q src tests

## Disclaimer

This project is an independent command-line client that uses the Spotify Web API.

It is not affiliated with, endorsed by, or sponsored by Spotify.
