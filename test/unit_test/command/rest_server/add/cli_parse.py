import json
import pathlib
import subprocess
import sys
import textwrap
from argparse import Namespace
from typing import List

import pytest

from fake_api_server.model.api_config.apis import ResponseStrategy
from fake_api_server.model.command.rest_server.cmd_args import SubcmdAddArguments

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[5]
_BASE_ARGV = ["rest-server", "add", "--api-path", "/foo", "--http-method", "GET"]

# The command line parser keeps its sub-command registry in class-level state, so it is built in a fresh interpreter to
# stay independent of every other test. It prints the parsed namespace as JSON.
_PARSE_SCRIPT = textwrap.dedent(
    """
    import json, sys
    sys.argv = ["fake"] + sys.argv[1:]
    from fake_api_server.command._parser import FakeAPIServerCommandParser
    parsed = FakeAPIServerCommandParser().parse().parse_args(sys.argv[1:])
    print(json.dumps(vars(parsed), default=str))
    """
)


def _parse_with_real_argparse(extra_argv: List[str]) -> Namespace:
    result = subprocess.run(
        [sys.executable, "-c", _PARSE_SCRIPT, *_BASE_ARGV, *extra_argv],
        cwd=_REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return Namespace(**json.loads(result.stdout.strip().splitlines()[-1]))


class TestAddOptionsWithRealArgparse:
    """Parse through the real argparse parser, not a hand-built *Namespace*."""

    def test_repeated_parameters_option_is_accepted(self):
        args = _parse_with_real_argparse(["--parameters", '{"name": "a"}', "--parameters", '{"name": "b"}'])

        assert args.parameters == ['{"name": "a"}', '{"name": "b"}']

    def test_response_value_option_is_accepted(self):
        args = _parse_with_real_argparse(["--response-strategy", "string", "--response-value", "This is foo."])

        assert args.response_value == ["This is foo."]

    @pytest.mark.parametrize(
        ("strategy", "expected_response_value"),
        [("string", ["OK."]), ("file", ["OK."]), ("object", [])],
    )
    def test_omitted_options_get_effective_defaults(self, strategy: str, expected_response_value: list):
        args = _parse_with_real_argparse(["--response-strategy", strategy])

        deserialized = SubcmdAddArguments.deserialize(args)

        assert deserialized.parameters == []
        assert deserialized.response_strategy is ResponseStrategy(strategy)
        assert deserialized.response_value == expected_response_value
