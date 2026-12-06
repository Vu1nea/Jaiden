import ast

import pandas as pd


def parse_ner(cell):
    """Parse a RecipeNLG NER cell into a list of ingredient strings.

    Shared by export.py and build_tags.py so the strings they produce can't diverge.
    NaN cells give [], NaN items are dropped, and nothing else is normalized.
    """
    if pd.isna(cell):
        return []
    return [x for x in ast.literal_eval(cell) if not pd.isna(x)]
