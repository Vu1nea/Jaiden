import sys
from pathlib import Path

import pandas as pd

from ner import parse_ner

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / 'RecipeNLG_dataset.csv'
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / 'unique_values.csv'

df = pd.read_csv(SRC)

ner_lists = df['NER'].apply(parse_ner)
# unique() keeps first-seen order. Batch numbers in labeled/ and labeled_manual/ depend on this
# exact row order, so don't sort or reshuffle.
unique_ner = pd.Series(ner_lists.explode().dropna().unique(), name='NER')
unique_ner.to_csv(OUT, index=False)
