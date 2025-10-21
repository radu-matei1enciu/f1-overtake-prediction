from typing import List
import pandas as pd

def filter_races(df: pd.DataFrame, race_names: List[str]) -> pd.DataFrame:
    """
    Filter dataframe to only include specified Grand Prix races.

    Args:
        df: Full dataframe containing data of all races
        race_names: List of race names to keep (e.g., ['Monaco Grand Prix', 'British Grand Prix'])

    Returns:
        Filtered dataframe containing only the specified races

    Example:
        >>> df = pd.read_csv('data/raw/laps.csv')
        >>> races = ['Monaco Grand Prix', 'Silverstone Grand Prix']
        >>> filtered_df = filter_races(df, races)
    """
    if 'track' not in df.columns:
        raise ValueError("DataFrame must contain 'track' column")

    filtered_df = df[df['track'].isin(race_names)].copy()

    # Warn if some races weren't found
    missing_races = set(race_names) - set(filtered_df['track'].unique())
    if missing_races:
        print(f"⚠️ Could not find these races in dataset: {missing_races}")

    return filtered_df

