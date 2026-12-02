"""
Half-day windows, window metrics and critical periods.

Half-day windows
----------------
After preprocessing, the epochs are split into consecutive windows of
``granularity`` = 112 epochs (112 x 384 s = 11.95 h, i.e. half a day), by row
order: window k contains rows 112k ... 112k + 111. An incomplete last window is
discarded.

Window metrics (for x in {source, target, head})
-----------------------------------------------
    x_correctness         mean of the per-epoch correctness_x
    x_min                 minimum of the per-epoch correctness_x
    x_cv                  coefficient of variation, CV = 100 * std(correctness_x) / mean(correctness_x)
                          (pandas sample standard deviation, ddof = 1)
    total_missed_slots    sum of the missed slots of the 112 epochs
    missed_slots_max      maximum number of missed slots in a single epoch
    average_missed_slots  AMS = mean number of missed slots per epoch
    missed_slots_cv       CV of the per-epoch missed slots

Critical periods
----------------
A window is flagged on a metric when it lies in the worst ``percentile`` % (1 %)
of all windows of the dataset (numpy percentile, linear interpolation):

    source flag         source_min <= P1(source_min)
    target flag         target_min <= P1(target_min)
    head flag           head_min   <= P1(head_min)
    missed-slots flag   total_missed_slots >= P99(total_missed_slots)

    safety_score   = source flag + target flag      (0, 1 or 2)
    liveness_score = head flag + missed-slots flag  (0, 1 or 2)

Windows with a score >= 1 are critical; consecutive critical windows are merged
into a single critical period, whose CV and AMS are then recomputed over all
its epochs.

The function bodies below are the ones used to produce the results of the paper.
"""

import pandas as pd
import numpy as np


def group_by(df,col_to_group):
    """
    Count the epochs for each value of a column (used for the distribution figures).
    Note: the column is rounded to 3 decimals in place, as in the original analysis.

    Parameters:
    df: df_epoch_metrics
    col_to_group: The name of the column that will be used to group by
    """
    df[col_to_group] = df[col_to_group].round(3)
    df = df.groupby(by=col_to_group).count().reset_index()
    return df

def most_frequent(series):
    """Most frequent value of a series (used for the date of a window)."""
    return series.mode().iloc[0]

def min_max(series):
    """'first-last' string of a series of epochs."""
    return f'{series.min()} - {series.max()}'

def binning_data(df,values_col):
    """
    Assign each epoch to a correctness bin: [0, L] then 4 equal bins between L and 100,
    with L = 66 % for source and target (two-thirds bound) and L = 50 % for head (majority bound).

    Parameters:
    df: The name of the dataframe with all the data
    values_col: The name of the column whose values will be used to categorize each epoch in bins.
    """
    if 'source' in values_col:
        bins = np.linspace(66,100,5)
        bins = np.append(0,bins)
        labels = [f"{round(bins[i], 3)}-{round(bins[i+1], 3)}" for i in range(len(bins) - 1)]
        df['source_bin'] = pd.cut(df[values_col], bins=bins, labels=labels, include_lowest=True)
    if 'target' in values_col:
        bins = np.linspace(66,100,5)
        bins = np.append(0,bins)
        labels = [f"{round(bins[i], 3)}-{round(bins[i+1], 3)}" for i in range(len(bins) - 1)]
        df['target_bin'] = pd.cut(df[values_col], bins=bins, labels=labels, include_lowest=True)
    if 'head' in values_col:
        bins = np.linspace(50,100,5)
        bins = np.append(0,bins)
        labels = [f"{round(bins[i], 3)}-{round(bins[i+1], 3)}" for i in range(len(bins) - 1)]
        df['head_bin'] = pd.cut(df[values_col], bins=bins, labels=labels, include_lowest=True)
    return df

def coefficient_variation(series):
    """CV (%) = 100 * standard deviation (ddof = 1) / mean."""
    return series.std()/series.mean() * 100

def group_epochs_granularity(df_epochs,granularity):
    """
    Split the epochs into consecutive windows of `granularity` epochs and compute the window metrics
    (mean, minimum and CV of each correctness; total, maximum, mean and CV of missed slots).
    Incomplete windows are discarded.
    Note: helper columns (e.g. total_missed_slots) are also added to df_epochs in place,
    as in the original analysis; summary_stats_bad_epochs relies on them.

    Parameters:
    df_epochs: The name of the dataframe with all the epochs
    granularity: The number used to group epochs into time periods (112 = half a day)
    """
    df_epochs.reset_index(drop=True,inplace=True)
    df_epochs['time_periods'] = (df_epochs.index // granularity)

    df_epochs['source_cv'] = df_epochs['source_correctness']
    df_epochs['target_cv'] = df_epochs['target_correctness']
    df_epochs['head_cv'] = df_epochs['head_correctness']
    df_epochs['missed_slots_cv'] = df_epochs['missed_slots']

    df_epochs['source_min']=df_epochs['source_correctness']
    df_epochs['target_min']=df_epochs['target_correctness']
    df_epochs['head_min']=df_epochs['head_correctness']
    df_epochs['missed_slots_max']=df_epochs['missed_slots']

    df_epochs['total_missed_slots']=df_epochs['missed_slots']
    df_epochs['average_missed_slots']=df_epochs['missed_slots']


    df_epochs_grouped = df_epochs.groupby(by='time_periods').agg({'epoch':min_max,'num_att_vals':"sum",'missing_source':"sum",'missing_target':"sum",'missing_head':"sum",'num_active_vals':"sum",'start_time':min,'date':most_frequent,'slashed_vals_epoch':"sum",'epoch_count':"sum",
                                                                  'source_correctness':'mean','target_correctness':'mean','source_cv':coefficient_variation,'target_cv':coefficient_variation,'source_min':min,'target_min':min,
                                                                  'head_correctness':'mean','head_cv':coefficient_variation,'missed_slots_cv':coefficient_variation,'head_min':min,'missed_slots_max':max,'total_missed_slots':'sum','average_missed_slots':'mean'}).reset_index()

    df_epochs_grouped[['first_epoch','last_epoch']] =df_epochs_grouped['epoch'].str.split('-', expand=True)
    df_epochs_grouped['first_epoch']=df_epochs_grouped['first_epoch'].astype(int)
    df_epochs_grouped['last_epoch']=df_epochs_grouped['last_epoch'].astype(int)


    df_epochs_grouped = df_epochs_grouped[df_epochs_grouped['epoch_count']==granularity]

    return df_epochs_grouped

def score_periods(df_grouped,percentile):
    """
    Flag the windows that lie in the worst `percentile` % of all windows, for each metric,
    and compute the safety score (source + target flags) and the liveness score
    (head + missed-slots flags).

    Parameters:
    df_grouped: The name of the epochs dataframe grouped by n number of epochs (depends on granularity)
    percentile: The value used to determine the desired percentile level
    """
    df_grouped[f"source_{percentile}p"] = np.where(df_grouped['source_min'] <= np.percentile(df_grouped['source_min'],percentile),1,0)
    df_grouped[f"target_{percentile}p"] = np.where(df_grouped['target_min'] <= np.percentile(df_grouped['target_min'],percentile),1,0)
    df_grouped[f"head_{percentile}p"] = np.where(df_grouped['head_min'] <= np.percentile(df_grouped['head_min'],percentile),1,0)
    df_grouped[f"missed_slots_{percentile}p"] = np.where(df_grouped['total_missed_slots'] >= np.percentile(df_grouped['total_missed_slots'],100-percentile),1,0)

    df_grouped['safety_score'] = df_grouped[f"source_{percentile}p"]+df_grouped[f"target_{percentile}p"]
    df_grouped['liveness_score'] = df_grouped[f"head_{percentile}p"]+df_grouped[f"missed_slots_{percentile}p"]
    return df_grouped

def calculate_bad_periods(df_grouped,min_score,analysis_type):
    """
    Keep the critical windows.

    Parameters:
    df_grouped: The name of the epochs dataframe grouped by n number of epochs (depends on granularity)
    min_score: The threshold value for filtering data. Only time periods with a score equal to or greater than this value will be included in the resulting DataFrame
    analysis_type: The type of analysis: 'safety' or 'liveness'. The score of this type is compared to min_score.
    """
    df_grouped = df_grouped[df_grouped[f'{analysis_type}_score']>=min_score]
    return df_grouped

def group_consecutive_bad_safety_periods(df):
    """
    Merge consecutive safety-critical windows into critical periods and recompute
    the source and target correctness over the whole period (same formula as per epoch,
    applied to the summed counts).
    """
    df = df.sort_values(by='time_periods',ascending=True)
    df['new_group']= (df['time_periods'].diff() != 1).cumsum()
    df_grouped = df.groupby(by='new_group').agg({'epoch':min_max,'num_att_vals':"sum",'missing_source':"sum",'missing_target':"sum",'num_active_vals':"sum",'start_time':min,'date':most_frequent,'slashed_vals_epoch':"sum",'epoch_count':"sum",
                                                                    'safety_score':'sum','source_min':min,'target_min':min}).reset_index()
    df_grouped[['first_epoch', 'last_epoch']] = df_grouped['epoch'].apply(lambda x: pd.Series([min(map(int, x.split('-'))), max(map(int, x.split('-')))]))
    df_grouped['epoch'] = df_grouped['first_epoch'].astype(str) + '-' + df_grouped['last_epoch'].astype(str)
    df_grouped['source_correctness']=(1-((df_grouped['num_active_vals'] - df_grouped['num_att_vals'] + df_grouped['missing_source']) / df_grouped['num_active_vals']
    ).round(5))*100
    df_grouped['target_correctness']=(1-((df_grouped['num_active_vals'] - df_grouped['num_att_vals'] + df_grouped['missing_target']) / df_grouped['num_active_vals']
    ).round(5))*100
    return df_grouped

def summary_stats_bad_epochs(df_epoch_metrics,df_bad_periods):
    """
    For each safety-critical period, compute over all its epochs the source, target and head CV
    and the average missed slots per epoch (AMS), and give it a label (period1, period2, ...).

    Parameters:
    df_epoch_metrics: The name of the epochs dataframe.
    df_bad_periods: The name of the dataframe with problematic periods
    """
    final_epochs = []

    for i, row in df_bad_periods.iterrows():
        start, end = map(int, row['epoch'].split('-'))

        period_df = df_epoch_metrics[(df_epoch_metrics['epoch'] >= start) & (df_epoch_metrics['epoch'] <= end)]

        source_cv = (period_df['source_correctness'].std() / period_df['source_correctness'].mean()) * 100
        target_cv = (period_df['target_correctness'].std() / period_df['target_correctness'].mean()) * 100
        head_cv = (period_df['head_correctness'].std() / period_df['head_correctness'].mean()) * 100
        average_missed_slots = (period_df['total_missed_slots'].sum() / period_df['total_missed_slots'].count())

        final_epochs.append({
            "epoch": row['epoch'],
            "source_cv": source_cv,
            "target_cv": target_cv,
            "head_cv": head_cv,
            "average_missed_slots": average_missed_slots,
            "label": f"period{i+1}"
        })

    df_instability = pd.DataFrame(final_epochs)
    df_bad_periods = df_bad_periods.merge(df_instability, on="epoch", how="left")

    return df_bad_periods

def group_liveness_consecutive_periods(df):
    """
    Merge consecutive liveness-critical windows into critical periods and recompute
    the head correctness (summed counts) and the AMS (total missed slots / number of epochs)
    over the whole period.
    """
    df = df.sort_values(by='time_periods',ascending=True)
    df['new_group']= (df['time_periods'].diff() != 1).cumsum()
    df_grouped = df.groupby(by='new_group').agg({'epoch':min_max,'num_att_vals':"sum",'missing_head':"sum",'num_active_vals':"sum",'start_time':min,'date':most_frequent,'slashed_vals_epoch':"sum",'epoch_count':"sum",
                                                                    'total_missed_slots':'sum','liveness_score':'sum','head_min':min,'missed_slots_max':max,}).reset_index()
    df_grouped[['first_epoch', 'last_epoch']] = df_grouped['epoch'].apply(lambda x: pd.Series([min(map(int, x.split('-'))), max(map(int, x.split('-')))]))
    df_grouped['epoch'] = df_grouped['first_epoch'].astype(str) + '-' + df_grouped['last_epoch'].astype(str)
    df_grouped['average_missed_slots']=(df_grouped['total_missed_slots']/df_grouped['epoch_count']).round(2)
    df_grouped['head_correctness']=(1-((df_grouped['num_active_vals'] - df_grouped['num_att_vals'] + df_grouped['missing_head']) / df_grouped['num_active_vals']
    ).round(5))*100
    return df_grouped

def summary_stats_liveness_bad_epochs(df_liveness_epochs,df_liveness_bad_periods):
    """
    For each liveness-critical period, compute the head CV over all its epochs
    and give it a label (period1, period2, ...).

    Parameters:
    df_liveness_epochs: The name of the epochs dataframe.
    df_liveness_bad_periods: The name of the dataframe with problematic periods
    """

    final_epochs = []

    for i, row in df_liveness_bad_periods.iterrows():
        start, end = map(int, row['epoch'].split('-'))

        period_df = df_liveness_epochs[(df_liveness_epochs['epoch'] >= start) & (df_liveness_epochs['epoch'] <= end)]

        head_cv = (period_df['head_correctness'].std() / period_df['head_correctness'].mean()) * 100

        final_epochs.append({
            "epoch": row['epoch'],
            "head_cv": head_cv,
            "label": f"period{i+1}"
        })

    df_cv = pd.DataFrame(final_epochs)
    df_liveness_bad_periods = df_liveness_bad_periods.merge(df_cv, on="epoch", how="left")

    return df_liveness_bad_periods
