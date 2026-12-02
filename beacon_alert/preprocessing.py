"""
Loading and per-epoch preprocessing of the GotEth data.

Input data
----------
The analysis uses two per-epoch tables exported from the database of GotEth
(https://github.com/migalabs/goteth), the open-source Ethereum consensus-layer
indexer developed by MigaLabs. In this repository both tables are distributed
already joined on the epoch number, in a single CSV file (see ``data/``):

    f_epoch             epoch number
    f_timestamp         start time of the epoch (Unix seconds, UTC)
    f_num_active_vals   N_active: number of active validators in the epoch
    f_num_att_vals      N_att: number of validators whose attestation was included
    f_missing_source    M_source: attesting validators whose source vote was not correct
    f_missing_target    M_target: attesting validators whose target vote was not correct
    f_missing_head      M_head: attesting validators whose head vote was not correct
    f_num_slashed_vals  cumulative number of slashed validators
    total_missed_slots  number of slots of the epoch (out of 32) with no block

Per-epoch formulas
------------------
Correctness of attestation type x in {source, target, head}:

    correctness_x = 100 * (1 - round((N_active - N_att + M_x) / N_active, 5))

N_active - N_att counts the validators that did not attest at all, and M_x
counts those that attested with an incorrect x vote. Correctness is therefore
the share of active validators that cast a correct x vote. It is
COUNT-WEIGHTED (each validator counts once), not weighted by effective balance.

Slashed validators per epoch = first difference of f_num_slashed_vals
(0 for the first epoch of the dataset).

Cleaning
--------
* rows without N_att are dropped, and duplicated epochs keep their first row;
* epochs with a negative correctness (inconsistent counts) are dropped;
* epochs without a missed-slots value are dropped when the two tables are merged.

The function bodies below are the ones used to produce the results of the paper.
"""

import pandas as pd
import numpy as np

# Raw columns of each source table, as exported from GotEth.
EPOCH_METRICS_COLUMNS = ['f_num_att_vals', 'f_epoch', 'f_timestamp', 'f_missing_source', 'f_missing_target',
                         'f_missing_head', 'f_num_active_vals', 'f_num_slashed_vals']
MISSED_SLOTS_COLUMNS = ['f_epoch', 'total_missed_slots']


def load_dataset(path):
    """
    Read the joined CSV file and split it back into the two raw GotEth tables.

    Returns:
    (df_epoch_metrics, df_missed_slots), with the same columns as the original
    GotEth exports, ready for the preprocessing functions below.
    """
    df = pd.read_csv(path)
    df_epoch_metrics = df[EPOCH_METRICS_COLUMNS].copy()
    df_missed_slots = df[MISSED_SLOTS_COLUMNS].copy()
    return df_epoch_metrics, df_missed_slots


def process_epoch_metrics(df):
    '''This function preprocesses a CSV table from the GotEth database of epoch metrics, containing data on missing attestations and participation for all epochs.
    It keeps the useful columns, sorts by epoch, converts the timestamp to a date and a start time (UTC),
    computes the number of slashed validators per epoch and adds an epoch counter (1 per row).
    '''
    columns_to_keep=['f_num_att_vals','f_epoch','f_timestamp','f_missing_source','f_missing_target','f_missing_head','f_num_active_vals','f_num_slashed_vals']
    df = df[columns_to_keep]
    df.sort_values('f_epoch', ascending=True, inplace=True)
    df['time'] = pd.to_datetime(df['f_timestamp'], unit='s')
    df['date'] = df['time'].dt.date
    df['time'] = df['time'].dt.strftime('%H:%M:%S')
    df.drop(columns=['f_timestamp'], inplace=True)
    df['slashed_vals_epoch'] = df['f_num_slashed_vals'].diff().fillna(0).astype(int)
    df.rename(columns={
        'f_num_att_vals': 'num_att_vals',
        'f_epoch': 'epoch',
        'time': 'start_time',
        'f_missing_source': 'missing_source',
        'f_missing_target': 'missing_target',
        'f_missing_head': 'missing_head',
        'f_num_active_vals': 'num_active_vals'
    }, inplace=True)
    df['epoch_count'] = 1
    df.reset_index(drop=True, inplace=True)
    return df

def drop_duplicates(df):
    """
    Drop rows without attestation data and keep a single row per epoch.

    Parameters:
    df: df_epoch_metrics
    """
    df = df.dropna(subset=['num_att_vals'])
    df = df.drop_duplicates(subset=['epoch'])
    return df

def calculate_correctness_percentages(df):
    """
    Source, target and head correctness of each epoch (count-weighted, in %):
        correctness_x = 100 * (1 - round((N_active - N_att + M_x) / N_active, 5))

    Parameters:
    df: df_epoch_metrics
    """
    df['source_correctness'] = (1-((df['num_active_vals'] - df['num_att_vals'] + df['missing_source']) / df['num_active_vals']).round(5))*100
    df['target_correctness'] = (1-((df['num_active_vals'] - df['num_att_vals'] + df['missing_target']) / df['num_active_vals']).round(5))*100
    df['head_correctness'] = (1-((df['num_active_vals'] - df['num_att_vals'] + df['missing_head']) / df['num_active_vals']).round(5))*100

    return df

def drop_wrong_values(df):
    """
    Drop epochs with a negative correctness, which indicate inconsistent counts.

    Parameters:
    df: df_epoch_metrics
    """
    df = df[df['source_correctness']>=0]
    df = df[df['target_correctness']>=0]
    df = df[df['head_correctness']>=0]
    return df

def preprocess_df_missed_slots(df_missed_slots):
    """
    Drop empty rows and rename the columns of the missed-slots table
    (f_epoch -> epoch, total_missed_slots -> missed_slots).
    """
    df_missed_slots = df_missed_slots.dropna()
    df_missed_slots = df_missed_slots.rename(columns={'f_epoch':'epoch','total_missed_slots':'missed_slots'})
    return df_missed_slots

def merge_missed_slots_attestations(df_missed_slots,df_attestations):
    """
    Add the number of missed slots to each epoch. Epochs without a missed-slots value are dropped.
    """
    df_attestations = df_attestations.merge(df_missed_slots,on='epoch',how='left')
    df_attestations = df_attestations.dropna()
    df_attestations['missed_slots'] = df_attestations['missed_slots'].astype(int)
    return df_attestations


def prepare_epochs(path):
    """
    Full per-epoch pipeline, in the same order as in the analysis notebooks:
    load -> process -> deduplicate -> correctness -> drop wrong values -> merge missed slots.

    Returns the per-epoch DataFrame used by all the following steps.
    """
    df_epoch_metrics, df_missed_slots = load_dataset(path)

    df_epoch_metrics = process_epoch_metrics(df_epoch_metrics)
    df_epoch_metrics = drop_duplicates(df_epoch_metrics)
    df_epoch_metrics = calculate_correctness_percentages(df_epoch_metrics)
    df_epoch_metrics = drop_wrong_values(df_epoch_metrics)

    df_missed_slots = preprocess_df_missed_slots(df_missed_slots)
    df_epoch_metrics = merge_missed_slots_attestations(df_missed_slots, df_epoch_metrics)
    return df_epoch_metrics
