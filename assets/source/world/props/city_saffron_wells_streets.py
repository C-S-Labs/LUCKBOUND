"""Saffron Wells' paving: sandstone tiles, a course of fired brick now and then. The work is done in town_paving.py."""
import pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import town_paving

if __name__ == "__main__":
    town_paving.main("saffron_wells")
