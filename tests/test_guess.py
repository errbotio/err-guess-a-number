import importlib.metadata
import queue
import time
from pathlib import Path
from unittest.mock import patch

from errbot.utils import entry_point_plugins, find_roots

from guess import Guess, GuessFlows

pytest_plugins = ["errbot.backends.test"]


def _wait_for_flow_end(testbot, timeout: float = 2.0) -> None:
    deadline = time.monotonic() + timeout
    while testbot.bot.flow_executor.in_flight and time.monotonic() < deadline:
        time.sleep(0.01)


class TestPackaging:
    def test_entry_point_registered(self):
        eps = importlib.metadata.entry_points(group="errbot.plugins")
        names = [ep.name for ep in eps]
        assert "guess" in names

        ep = next(ep for ep in eps if ep.name == "guess")
        plugin_cls = ep.load()
        assert plugin_cls is Guess
        assert GuessFlows.__name__ == "GuessFlows"

    def test_entry_point_discovers_plug_and_flow_files(self):
        paths = entry_point_plugins("errbot.plugins")
        plug_files = [Path(p) / "guess.plug" for p in paths if (Path(p) / "guess.plug").exists()]
        flow_files = [Path(p) / "guess.flow" for p in paths if (Path(p) / "guess.flow").exists()]
        assert plug_files, "Expected guess.plug to be discoverable via errbot.plugins entry point"
        assert flow_files, "Expected guess.flow to be discoverable via errbot.plugins entry point"

    def test_repo_root_discovers_plug_and_flow_files(self):
        repo_root = Path(__file__).resolve().parent.parent
        expected = str(repo_root / "src" / "guess")
        assert expected in find_roots(str(repo_root))
        assert expected in find_roots(str(repo_root), "*.flow")


class TestGuessFlow:
    def _start_game(self, testbot, target: int):
        with patch("random.randint", return_value=target) as mock_randint:
            testbot.push_message("!tryme")
            assert testbot.pop_message() == "Guess a number between 0 and 99!"
            hint = testbot.pop_message()
            assert "You are in the flow guess" in hint
            mock_randint.assert_called_once_with(0, 99)

    def test_plugin_and_flow_loaded(self, testbot):
        testbot.push_message("!status plugins")
        assert "guess" in testbot.pop_message()

        testbot.push_message("!flows list")
        assert "guess" in testbot.pop_message()

        testbot.push_message("!flows show guess")
        flow_diagram = testbot.pop_message()
        assert "tryme" in flow_diagram
        assert "guessing" in flow_diagram

        testbot.push_message("!help guess")
        assert "tryme" in testbot.pop_message()

    def test_guessing_ignored_outside_flow(self, testbot):
        testbot.push_message("42")
        try:
            response = testbot.pop_message(timeout=1)
        except queue.Empty:
            response = None
        assert response is None
        assert not testbot.bot.flow_executor.in_flight

    def test_full_game_win(self, testbot):
        self._start_game(testbot, target=42)

        assert len(testbot.bot.flow_executor.in_flight) == 1
        testbot.push_message("!flows status")
        assert "guess" in testbot.pop_message()

        testbot.push_message("20")
        assert testbot.pop_message() == "More! 9 tries left"

        testbot.push_message("70")
        assert testbot.pop_message() == "Less! 8 tries left"

        testbot.push_message("42")
        assert testbot.pop_message() == "You won !"

        _wait_for_flow_end(testbot)
        assert not testbot.bot.flow_executor.in_flight
        testbot.push_message("!flows status")
        assert "No Flow started." in testbot.pop_message()

    def test_win_on_first_try(self, testbot):
        self._start_game(testbot, target=0)

        testbot.push_message("0")
        assert testbot.pop_message() == "You won !"

        _wait_for_flow_end(testbot)
        assert not testbot.bot.flow_executor.in_flight

    def test_lose_after_ten_tries(self, testbot):
        self._start_game(testbot, target=99)

        for remaining in range(9, 0, -1):
            testbot.push_message("50")
            assert testbot.pop_message() == f"More! {remaining} tries left"
            assert len(testbot.bot.flow_executor.in_flight) == 1

        testbot.push_message("50")
        assert testbot.pop_message() == "No more tries, you lost!"

        _wait_for_flow_end(testbot)
        assert not testbot.bot.flow_executor.in_flight

    def test_non_matching_input_does_not_consume_try(self, testbot):
        self._start_game(testbot, target=50)

        testbot.push_message("100")
        try:
            response = testbot.pop_message(timeout=1)
        except queue.Empty:
            response = None
        assert response is None

        testbot.push_message("25")
        assert testbot.pop_message() == "More! 9 tries left"

        testbot.push_message("50")
        assert testbot.pop_message() == "You won !"

        _wait_for_flow_end(testbot)
        assert not testbot.bot.flow_executor.in_flight

    def test_can_play_multiple_games(self, testbot):
        self._start_game(testbot, target=7)
        testbot.push_message("7")
        assert testbot.pop_message() == "You won !"
        _wait_for_flow_end(testbot)
        assert not testbot.bot.flow_executor.in_flight

        self._start_game(testbot, target=88)
        testbot.push_message("90")
        assert testbot.pop_message() == "Less! 9 tries left"
        testbot.push_message("88")
        assert testbot.pop_message() == "You won !"
        _wait_for_flow_end(testbot)
        assert not testbot.bot.flow_executor.in_flight
