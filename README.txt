BUYTRON E5 source bundle

Default model: two-token search stability with a correction-cue latch. Runtime code uses the Python standard library.

Extract the official Challenge 1 starter kit separately. From this directory, run:
  python -B <starter-kit>/evaluate.py --agent agent.py --log public-dev-output.jsonl

Run the included core tests with:
  python -B -m unittest discover -s tests -p "test_*.py" -v

The bundled confidence artifact was fit on synthetic requests; it is not real-shopper calibration. Public development metrics are evidence for that split only.
