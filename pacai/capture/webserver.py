"""
A simple HTTP server for viewing the results of a Capture tournament in a web browser.

Each run creates a new temp directory and serves files from there.
The web UI ('--ui-dir') is copied into this temp directory,
so the original UI files are never modified.
The tournament output ('--tournament-output-dir') is symlinked into the temp directory,
so new results show up live while a tournament is running.
"""

import argparse
import http.server
import os
import sys
import typing

import edq.filelib.spec
import edq.util.dirent

import pacai.core.log

DEFAULT_UI_DIR: str = os.getcwd()
DEFAULT_RESULTS_DIR: str = "tournament-output"
UI_CODE_DIR: str = 'ui'

class Handler(http.server.SimpleHTTPRequestHandler):
    """ A request handler that serves static files from 'ui_dir'. """

    ui_dir: str = DEFAULT_UI_DIR

    def __init__(self, *args: typing.Any, **kwargs: typing.Any) -> None:
        super().__init__(*args, directory = Handler.ui_dir, **kwargs)

def run(args: argparse.Namespace) -> int:
    """ Serve a capture tournament web UI and its results over HTTP. """

    base_temp_dir = edq.util.dirent.get_temp_dir(prefix = 'pacai-capture-tournament-')
    ui_temp_dir = os.path.join(base_temp_dir, UI_CODE_DIR)
    ui_tournament_output_temp_dir = os.path.join(ui_temp_dir, DEFAULT_RESULTS_DIR)

    ui_dir_filespec = edq.filelib.spec.FileSpec.parse(args.ui_dir)
    ui_dir_filespec.dest = UI_CODE_DIR
    ui_dir_filespec.create(DEFAULT_UI_DIR, base_temp_dir)

    tournament_output_dir = os.path.join(ui_temp_dir, DEFAULT_RESULTS_DIR)
    if (args.tournament_output_dir is not None):
        tournament_output_dir = os.path.abspath(args.tournament_output_dir)
        edq.util.dirent.remove(ui_tournament_output_temp_dir)
        edq.util.dirent.mkdir(tournament_output_dir)
        os.symlink(tournament_output_dir, ui_tournament_output_temp_dir)

    Handler.ui_dir = ui_temp_dir
    with http.server.HTTPServer(("", args.port), Handler) as httpd:
        url = f"http://127.0.0.1:{args.port}"

        print()
        print(f"Serving files from: {ui_temp_dir}")
        print(f"Using the web UI from: {ui_dir_filespec.source}")
        print(f"Using the results from: {tournament_output_dir}")
        print(f"Open in your browser: {url}")
        print()
        print("Press Ctrl+C to stop the server.")
        print()

        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")

    return 0

def set_cli_args(parser: argparse.ArgumentParser) -> None:
    """
    Set specific CLI arguments.
    This is a sibling to init_from_args(), as the arguments set here can be interpreted there.
    """

    parser.add_argument('--ui-dir', dest = 'ui_dir',
            action = 'store', type = str, default = DEFAULT_UI_DIR,
            help = ('The directory containing the web UI to serve.'
                    + ' This is a file spec,'
                    + ' see https://github.com/edulinq/python-utils/blob/main/edq/filelib/README.md'
                    + ' for the format (default: %(default)s).'))

    parser.add_argument('--tournament-output-dir', dest = 'tournament_output_dir',
            action = 'store', type = str, default = None,
            help = ('The output directory of a tournament run.'
                    + " It should contain a 'results' directory with one subdirectory per tournament run, named by the tournament ID."
                    + " Each run's subdirectory should contain a 'results.json' file and a 'matches' directory."
                    + " This directory can optionally include other tournament resources the UI implementation uses."
                    + f" If not set, the '{DEFAULT_RESULTS_DIR}' directory inside the web UI directory is used."))

    parser.add_argument('--port', dest = 'port',
            action = 'store', type = int, default = 8000,
            help = 'The port to listen on (default: %(default)s).')

def _parse_args(parser: argparse.ArgumentParser) -> argparse.Namespace:
    """ Parse the args from the parser returned by _get_parser(). """

    args = parser.parse_args()

    # Parse logging arguments.
    args = pacai.core.log.init_from_args(parser, args)

    return args

def _get_parser() -> argparse.ArgumentParser:
    """ Get a parser with all the options set to serve the tournament web UI. """

    parser = argparse.ArgumentParser(description = __doc__.strip())

    # Add logging arguments.
    pacai.core.log.set_cli_args(parser)

    # Add specific options.
    set_cli_args(parser)

    return parser

def main() -> int:
    """ Parse the command-line arguments and start the web server. """

    args = _parse_args(_get_parser())
    return run(args)

if __name__ == '__main__':
    sys.exit(main())
