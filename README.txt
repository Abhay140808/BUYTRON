This is the BUYTRON E5 source bundle

--> agent.py is the adapter for BUYTRON E5 (it exposes BUYTRON E5 through the AgentX evaluator’s Agent interface)

--> Default model (BUYTRON E5): two-token search stability with a correction-cue latch. 

--> Runtime code uses the Python standard library.

--> Run the included core tests with:
      python -B -m unittest discover -s tests -p "test_*.py" -v

The bundled confidence artifact was fit on synthetic requests. Public development metrics are evidence for that split only.
