"""The metadata helper of one run, started by the Claude Driver with a private channel."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), 'src'))

from arbol_claude_driver.metadata import helper_entry  # noqa: E402

if __name__ == '__main__':
    helper_entry(sys.argv[1:])
