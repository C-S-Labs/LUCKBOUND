"""Highwatch's paving: slabs set in arrowheads, with copper laid across to carry the lightning off. The work is done in town_paving.py."""
import pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import town_paving

if __name__ == "__main__":
    town_paving.main("highwatch")
