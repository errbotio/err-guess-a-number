err-guess-a-number
==================

*This is an example plugin and conversation flow for [errbot](https://errbot.io/)
implementing a guess-a-number game.*


Installation
------------

### Using Errbot's `!repos install`

Execute `!repos install errbotio/err-guess-a-number`.

### Using `pip` (entry point package)

```bash
pip install git+https://github.com/errbotio/err-guess-a-number.git
```

Errbot will automatically discover both the plugin and its flow via the `errbot.plugins` entry point.


Usage
-----

Execute `!help guess` to get an overview of available commands, or `!flows list` to see available flows.

### Examples

Start a guessing game:

```text
!tryme
```

Then reply with numbers between `0` and `99` until you guess the right number or run out of tries:

```text
50
25
37
```

Inspect the structure of the flow:

```text
!flows show guess
Flow guess
  ⤷tryme
    ⤷guessing
       ⥀
       ⤷END
```

Graphically:

![Flow](guess.png)


Testing & Development
---------------------

Requires Python 3.12 or newer.

1. Create a virtual environment and install the plugin with development dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install ".[dev]"
   ```

2. Run the test suite:

   ```bash
   pytest -v
   ```

3. Run linting, import sorting, and formatting checks (or install the git pre-commit hook):

   ```bash
   ruff check .
   ruff format --check .
   ```

   To run checks automatically before every commit:

   ```bash
   pre-commit install
   pre-commit run --all-files
   ```
