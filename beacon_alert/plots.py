"""
Figures of the paper.

Each function draws one figure and saves it as PNG (and PDF for some) in the
current working directory, under the file name used in the paper sources.
The plots only display results; they do not change any value.
The Level colors follow the Beacon Alert levels (1 = red ... 4 = green).
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from .metrics import group_by
import math
from sklearn.preprocessing import MinMaxScaler
from matplotlib.lines import Line2D


def _clip_eras(hard_forks, dates):
    """
    Keep only the hard-fork eras that overlap the plotted dates, clipped to them, so that
    their labels stay inside the figure when the dataset covers a short period.
    On the full dataset (Dec. 2020 onwards) the eras are unchanged.
    """
    first, last = pd.to_datetime(min(dates)), pd.to_datetime(max(dates))
    clipped = []
    for era in hard_forks:
        start, end = max(pd.to_datetime(era["start"]), first), min(pd.to_datetime(era["end"]), last)
        if start < end:
            clipped.append({**era, "start": start.strftime('%Y-%m-%d'), "end": end.strftime('%Y-%m-%d')})
    return clipped

def plot_all_epochs(df_epochs,att_type):
    """
    Parameters:
    df_epochs: The name of the epochs dataframe
    att_type: The type of attestation to be used for the figure ('source', 'target', or 'head').
    """
    last_date = df_epochs.iloc[-1]['date']
    last_date = last_date.strftime('%Y-%m-%d')
    last_date

    hard_forks = [
    {"start": "2020-12-01", "end": "2021-10-27", "color": "lightpink", "label": "Phase 0"},
    {"start": "2021-10-27", "end": "2022-09-06", "color": "silver", "label": "Altair"},
    {"start": "2022-09-06", "end": "2023-04-12", "color": "lightpink", "label": "Bellatrix"},
    {"start": "2023-04-12", "end": "2024-03-13", "color": "silver", "label": "Capella"},
    {"start": "2024-03-13", "end": last_date, "color": "lightpink", "label": "Deneb"}
]
    hard_forks = _clip_eras(hard_forks, df_epochs['date'])
    plt.rcParams.update({'font.size': 12})
    df_epochs['moving_average_30d']= df_epochs[f'{att_type}_correctness'].rolling(window=30).mean()

    fig,ax = plt.subplots()
    fig.set_size_inches(12,8)
    plt.plot(df_epochs['date'], df_epochs[f'{att_type}_correctness'],color='orange',label=f'{att_type.capitalize()} Correctness Percentage')
    plt.plot(df_epochs['date'], df_epochs['moving_average_30d'], label='30-Day Average', color='blue',linestyle='-',alpha=0.7)

    for i, period in enumerate(hard_forks):
        ax.axvspan(
            pd.to_datetime(period["start"]),
            pd.to_datetime(period["end"]),
            color=period["color"],
            alpha=0.2
        )
        mid_point = pd.to_datetime(period["start"]) + (pd.to_datetime(period["end"]) - pd.to_datetime(period["start"])) / 2
        offset_y = -20 if i % 2 == 0 else 20
        ax.annotate(
            period["label"],
            xy=(mid_point, ax.get_ylim()[1] * 0.85),
            xycoords='data',
            horizontalalignment='center',
            verticalalignment='center',
            fontsize=10,
            color='black',
            bbox=dict(facecolor='white', alpha=0.7, edgecolor='none', boxstyle='round,pad=0.5'),
            xytext=(0, offset_y),
            textcoords='offset points'
            )

    plt.axhline(y=np.percentile(df_epochs[f'{att_type}_correctness'],1), color='red', linestyle=':', label='1st Percentile')

    plt.xlim(df_epochs['date'].min(), df_epochs['date'].max())
    if att_type == 'head':
        plt.ylim(50,100)
    else:
        plt.ylim(66,100)

    plt.ylabel(f'{att_type.capitalize()} Correctness Percentage')
    plt.legend(loc='lower right')

    plt.title(f'{att_type.capitalize()} Correctness Percentages by Epochs')
    plt.savefig(f'all_epochs{att_type}.png')

def plot_all_epochs_missed_slots(df_epochs):

    last_date = df_epochs.iloc[-1]['date']
    last_date = last_date.strftime('%Y-%m-%d')
    last_date

    hard_forks = [
        {"start": "2020-12-01", "end": "2021-10-27", "color": "lightpink", "label": "Phase 0"},
        {"start": "2021-10-27", "end": "2022-09-06", "color": "silver", "label": "Altair"},
        {"start": "2022-09-06", "end": "2023-04-12", "color": "lightpink", "label": "Bellatrix"},
        {"start": "2023-04-12", "end": "2024-03-13", "color": "silver", "label": "Capella"},
        {"start": "2024-03-13", "end": last_date, "color": "lightpink", "label": "Deneb"}
    ]
    hard_forks = _clip_eras(hard_forks, df_epochs['date'])

    plt.rcParams.update({'font.size': 12})
    df_epochs['moving_average_30d']= df_epochs['missed_slots'].rolling(window=30).mean()

    fig,ax = plt.subplots()
    fig.set_size_inches(12,8)
    plt.plot(df_epochs['date'],df_epochs['missed_slots'],color='orange',label='Missed Slots')
    plt.plot(df_epochs['date'], df_epochs['moving_average_30d'], label='30-Day Average', color='blue',linestyle='-',alpha=0.7)

    for i, period in enumerate(hard_forks):
        ax.axvspan(
            pd.to_datetime(period["start"]),
            pd.to_datetime(period["end"]),
            color=period["color"],
            alpha=0.2
        )
        mid_point = pd.to_datetime(period["start"]) + (pd.to_datetime(period["end"]) - pd.to_datetime(period["start"])) / 2
        offset_y = -20 if i % 2 == 0 else 20
        ax.annotate(
            period["label"],
            xy=(mid_point, ax.get_ylim()[1] * 0.85),
            xycoords='data',
            horizontalalignment='center',
            verticalalignment='center',
            fontsize=10,
            color='black',
            bbox=dict(facecolor='white', alpha=0.7, edgecolor='none', boxstyle='round,pad=0.5'),
            xytext=(0, offset_y),
            textcoords='offset points'
            )

    plt.axhline(y=np.percentile(df_epochs['missed_slots'],99), color='red', linestyle=':', label='99th Percentile')

    plt.xlim(df_epochs['date'].min(), df_epochs['date'].max())
    plt.ylim(0,32)

    plt.ylabel('Missed Slots')
    plt.legend(loc='upper right')

    plt.title('Missed Slots per Epoch')
    plt.savefig('percentage-missed-slots.png')


def plot_distribution_epochs_by_correctness_pr(df_grouped,correctness_att_pr_col,epoch_col):
    """
    Parameters:
    df_grouped: The name of the dataframe of epochs grouped by correct attestations percetange (source, target or head)
    correctness_att_pr_col: The name of the column with the correctness percentage attestations (source, target or head) or the missed slots
    epoch_col: The name of the column with the epoch count
    """
    def name_col(correctness_att_pr_col):
        if 'source' in correctness_att_pr_col:
            return 'Distribution of Epochs by Correct Source Attestation Percentages'
        if 'target' in correctness_att_pr_col:
            return 'Distribution of Epochs by Correct Target Attestation Percentages'
        if 'head' in correctness_att_pr_col:
            return 'Distribution of Epochs by Correct Head Attestation Percentages'
        if 'slots' in correctness_att_pr_col:
            return 'Distribution of Epochs by Missed Slots'

    if any(x in correctness_att_pr_col for x in ['source', 'target', 'head']):
        plt.scatter(df_grouped[correctness_att_pr_col],df_grouped[epoch_col],s=10)
        plt.title(f'{name_col(correctness_att_pr_col)}')
        plt.ylabel('Epoch count')
        plt.xlabel(f"Correct {name_col(correctness_att_pr_col)}")
        plt.show()
    if 'missed_slots' in correctness_att_pr_col:
        bars = plt.bar(df_grouped[correctness_att_pr_col], df_grouped[epoch_col])
        plt.title(f'{name_col(correctness_att_pr_col)}')
        plt.ylabel('Epoch count')
        plt.xlabel(f"Correct {name_col(correctness_att_pr_col)}")
        plt.yscale('log')

        for bar, value in zip(bars, df_grouped[epoch_col]):
            plt.text(bar.get_x() + bar.get_width() / 2, value, str(value), ha='center', va='bottom', fontsize=10)

        plt.show()



def plot_distribution_bins(df_grouped,attestations_bins,epoch_count):
    """
    Parameters:
    df_grouped: The name of the dataframe grouped by bins
    epoch_count: The name of the column with the apoch count by bins
    """
    plt.figure(figsize=(8, 6))
    plt.xticks(rotation=45)
    plt.yscale('log')

    if 'source' in attestations_bins:
        plt.title('Distribution of Epochs by Correct Source Attestations Percentages')

        df_grouped['source_distribution_percentages'] = ((df_grouped[epoch_count]/df_grouped[epoch_count].sum()).round(5))*100

        bars = plt.bar(df_grouped[attestations_bins], df_grouped[epoch_count], color='orange', edgecolor='black')

        for i, (bar, value, percentage) in enumerate(zip(bars, df_grouped[epoch_count], df_grouped['source_distribution_percentages'])):
            plt.text(bar.get_x() + bar.get_width() / 2, value, str(value), ha='center', va='bottom', fontsize=10)
            plt.text(bar.get_x() + bar.get_width() / 2, value / 2, f"{percentage:.3f}%", ha='center', va='center', fontsize=10, color='black')

        plt.xlabel('Percentage of Correct Source Attestations')
        plt.ylabel('Epoch count')

    if 'target' in attestations_bins:
        plt.title('Distribution of Epochs by Correct Target Attestations Percentages')

        df_grouped['target_distribution_percentages'] = ((df_grouped[epoch_count]/df_grouped[epoch_count].sum()).round(5))*100

        bars = plt.bar(df_grouped[attestations_bins], df_grouped[epoch_count], color='orange', edgecolor='black')

        for i, (bar, value, percentage) in enumerate(zip(bars, df_grouped[epoch_count], df_grouped['target_distribution_percentages'])):
            plt.text(bar.get_x() + bar.get_width() / 2, value, str(value), ha='center', va='bottom', fontsize=10)
            plt.text(bar.get_x() + bar.get_width() / 2, value / 2, f"{percentage:.3f}%", ha='center', va='center', fontsize=10, color='black')

        plt.xlabel('Percentage of Correct Target Attestations')
        plt.ylabel('Epoch count')

    if 'head' in attestations_bins:
        plt.title('Distribution of Epochs by Correct Head Attestations Percentages')

        df_grouped['head_distribution_percentages'] = ((df_grouped[epoch_count]/df_grouped[epoch_count].sum()).round(5))*100

        bars = plt.bar(df_grouped[attestations_bins], df_grouped[epoch_count], color='orange', edgecolor='black')

        for i, (bar, value, percentage) in enumerate(zip(bars, df_grouped[epoch_count], df_grouped['head_distribution_percentages'])):
            plt.text(bar.get_x() + bar.get_width() / 2, value, str(value), ha='center', va='bottom', fontsize=10)
            plt.text(bar.get_x() + bar.get_width() / 2, value / 2, f"{percentage:.3f}%", ha='center', va='center', fontsize=10, color='black')

        plt.xlabel('Percentage of Correct Head Attestations')
        plt.ylabel('Epoch count')

    plt.tight_layout()
    plt.savefig(f'correctness_{attestations_bins}_att_bins')
    plt.show()


def plot_distribution_time_periods(df_grouped,att_type):
    """
    Parameters:
    df_grouped: The name of the epochs dataframe grouped by n number of epochs (depends on granularity)
    att_type: The type of attestation to be used for the figure ('source', 'target', or 'head').
    """

    last_date = df_grouped.iloc[-1]['date']
    last_date = last_date.strftime('%Y-%m-%d')
    last_date

    hard_forks = [
        {"start": "2020-12-01", "end": "2021-10-27", "color": "lightpink", "label": "Phase 0"},
        {"start": "2021-10-27", "end": "2022-09-06", "color": "silver", "label": "Altair"},
        {"start": "2022-09-06", "end": "2023-04-12", "color": "lightpink", "label": "Bellatrix"},
        {"start": "2023-04-12", "end": "2024-03-13", "color": "silver", "label": "Capella"},
        {"start": "2024-03-13", "end": last_date, "color": "lightpink", "label": "Deneb"}
    ]
    hard_forks = _clip_eras(hard_forks, df_grouped['date'])

    fig,ax1 = plt.subplots()
    fig.set_size_inches(12,8)
    ax1.plot(df_grouped['date'],df_grouped[f'{att_type}_correctness'],color='orange',label=f'Correctness {att_type.capitalize()} Average Percentages',linewidth=2)
    ax1.plot(df_grouped['date'], df_grouped[f'{att_type}_min'],color='blue', label=f'Correctness {att_type.capitalize()} Minimum Percentages',alpha=0.3, linewidth=0.8)

    for i, period in enumerate(hard_forks):
        ax1.axvspan(
            pd.to_datetime(period["start"]),
            pd.to_datetime(period["end"]),
            color=period["color"],
            alpha=0.2
            )
        mid_point = pd.to_datetime(period["start"]) + (pd.to_datetime(period["end"]) - pd.to_datetime(period["start"])) / 2

        if att_type == 'head':
            label_xy, label_coords, label_offset = (mid_point, 0.28 if i % 2 == 0 else 0.23), ('data', 'axes fraction'), (0, 0)
        else:
            label_xy, label_coords, label_offset = (mid_point, ax1.get_ylim()[1] * 0.85), 'data', (0, 30 if i % 2 == 0 else 20)

        ax1.annotate(
            period["label"],
            xy=label_xy,
            xycoords=label_coords,
            horizontalalignment='center',
            verticalalignment='center',
            fontsize=10,
            color='black',
            bbox=dict(facecolor='white', alpha=0.7, edgecolor='none', boxstyle='round,pad=0.5'),
            xytext=label_offset,
            textcoords='offset points')

    ax1.set_xlim(df_grouped['date'].min()+pd.Timedelta(days=2), df_grouped['date'].max())
    if att_type == 'head':
        ax1.set_ylim(50,100)
    else:
        ax1.set_ylim(66,100)

    ax1.yaxis.grid(True, linestyle="--", alpha=1)
    ax1.set_ylabel(f'Correctness Percentage Values')
    ax1.set_title(f'Evolution of Half-day {att_type.capitalize()} Correctness Metrics')
    ax1.axhline(y=np.percentile(df_grouped[f'{att_type}_correctness'],1), color='red', linestyle=':', label=f'1st Percentile ({att_type.capitalize()} Average)')
    ax1.legend(loc='lower left')

    ax2 = ax1.twinx()

    ax2.plot(df_grouped['date'], df_grouped[f'{att_type}_cv'],color='green', label=f'Correctness {att_type.capitalize()} Coefficient of Variation',alpha=0.6, linewidth=0.8)
    ax2.set_ylabel('Coefficient of Variation (%)')
    ax2.legend(loc='lower right')
    ax2.set_ylim(11,0)

    names = {'source': 'source_half_day', 'target': 'target_half_day', 'head': 'half_day_head'}
    plt.savefig(f'{names[att_type]}.png', dpi=300, bbox_inches='tight')

    plt.show()

def plot_distribution_bad_periods(df_bad_periods, df, save_path='safety_critical_periods'):
    """
    Parameters:
    df_bad_periods: DataFrame with problematic periods (high score).
    df: DataFrame with all epochs.
    save_path: File name without extension. The figure is saved as .png and .pdf.
               Set to None to skip saving.
    """
    final_epochs = []
    safety_colors = {3: "#D1A800", 2: "#FF7F0E", 1: "#A62020"}

    for i, row in df_bad_periods.iterrows():
        start, end = map(int, row['epoch'].split('-'))
        period_df = df[(df['epoch'] >= start) & (df['epoch'] <= end)]

        source_cv = ((period_df['source_correctness'].std() / period_df['source_correctness'].mean()) * 100).round(3)
        target_cv = ((period_df['target_correctness'].std() / period_df['target_correctness'].mean()) * 100).round(3)

        safety_level = row.get('safety_level', 1)
        plot_color = safety_colors.get(safety_level, "#D3D3D3")

        final_epochs.append({
            "start": start,
            "end": end,
            "source_cv": source_cv,
            "target_cv": target_cv,
            "label": f"Period {i+1}",
            "data": period_df,
            "color": plot_color
        })

    num_periods = len(final_epochs)
    cols = 4
    rows = (num_periods + cols - 1) // cols

    fig, axes = plt.subplots(rows, cols, figsize=(14, 20 if rows >= 4 else 5 * rows + 1))
    axes = axes.flatten()

    for idx, info in enumerate(final_epochs):
        ax = axes[idx]
        event = info['data']
        color = info['color']

        ax.set_facecolor(color)
        ax.patch.set_alpha(0.2)

        ax.plot(event['epoch'], event['source_correctness'], color='blue', alpha=0.8, label='Correctness Source %')
        ax.plot(event['epoch'], event['target_correctness'], color='orange', alpha=0.8, label='Correctness Target %')

        ax.set_ylim(66, 100)
        ax.set_title(f"{info['label']}\nSrc: {info['source_cv']:.3f}% / Tgt: {info['target_cv']:.3f}%",
                    fontsize=12, pad=10)

        ax.set_xlabel('')
        ax.tick_params(axis='x', rotation=0, labelsize=10)

        x_ticks = np.linspace(info['start'], info['end'], 4, dtype=int)
        ax.set_xticks(x_ticks)
        ax.set_xticklabels(x_ticks, fontsize=10)

        if idx % cols == 0:
            ax.set_ylabel('Correctness %', fontsize=12)
        else:
            ax.set_ylabel('')
        ax.tick_params(axis='y', labelsize=10)

        ax.grid(True, alpha=0.3)

    for ax in axes[num_periods:]:
        ax.set_visible(False)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='lower center',
              ncol=2, bbox_to_anchor=(0.5, -0.02),
              fontsize=12, framealpha=1)

    fig.tight_layout(rect=[0, 0.03, 1, 0.97])
    fig.suptitle('Epoch-Level Analysis of Half-Day Safety-Critical Periods',
                fontsize=16, y=0.99)

    if save_path:
        fig.savefig(f'{save_path}.png', dpi=300, bbox_inches='tight')

    plt.show()


def plot_safety_radar_charts_level_3(df_bad_periods):
    """
    Parameters:
    df_bad_periods: DataFrame with problematic periods.
    Only plots safety level 3 after normalization.
    """

    original_cols = ['source_min', 'target_min', 'source_cv', 'target_cv']
    display_cols = ['Src_min', 'Tgt_min', 'Src_CV', 'Tgt_CV']
    column_mapping = {
        'Src_min': 'Source Minimum',
        'Tgt_min': 'Target Minimum',
        'Src_CV': 'Source Coefficient of Variation',
        'Tgt_CV': 'Target Coefficient of Variation'
    }

    scaler = MinMaxScaler()
    df_scaled = df_bad_periods.copy()
    df_scaled[original_cols] = scaler.fit_transform(df_bad_periods[original_cols])

    df_level3 = df_scaled[df_bad_periods['safety_level'] == 3].copy()
    df_level3_labels = df_bad_periods[df_bad_periods['safety_level'] == 3]

    num_periods = len(df_level3)
    if num_periods == 0:
        print("No level 3 safety periods found")
        return

    num_cols = min(4, num_periods)
    num_rows = math.ceil(num_periods / num_cols)

    fig = plt.figure(figsize=(5 * num_cols, 5 * num_rows + 1))
    axes = [fig.add_subplot(num_rows, num_cols, i+1, polar=True) for i in range(num_periods)]

    angles = np.linspace(0, 2 * np.pi, len(original_cols), endpoint=False).tolist()
    angles += angles[:1]
    common_ylim = (0, 1)

    line_color, fill_color = ('#D1A800', '#E6C400')

    for idx in range(num_periods):
        ax = axes[idx]
        values = df_level3.iloc[idx][original_cols].values
        values = np.concatenate((values, [values[0]]))

        ax.plot(angles, values, linewidth=2, linestyle='solid',
               alpha=0.9, color=line_color)
        ax.fill(angles, values, alpha=0.5, color=fill_color,
               edgecolor="black", linewidth=1.5)

        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(display_cols, fontsize=14)
        ax.set_yticks(np.linspace(common_ylim[0], common_ylim[1], 5))
        ax.set_yticklabels([f"{y:.1f}" for y in np.linspace(common_ylim[0], common_ylim[1], 5)],
                         fontsize=12)
        ax.set_ylim(common_ylim)
        ax.grid(True, linewidth=0.5)

        if 'label' in df_level3_labels.columns:
            ax.set_title(f"{df_level3_labels.iloc[idx]['label'].capitalize()} (Level 3)",
                       fontsize=14,
                       color=line_color,
                       pad=15)

    legend_handles = [Line2D([0], [0],
                           label=f'{short} = {full}',
                           marker='',
                           linestyle='',
                           markersize=0)
                     for short, full in column_mapping.items()]

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.suptitle('Level 3 Safety-Critical Periods Radar Chart',
                fontsize=18,
                y=0.98)
    plt.savefig('radar_level3.png', dpi=150, bbox_inches='tight')
    plt.show()

def plot_safety_radar_charts_level_1_2(df_bad_periods):
    """
    Parameters:
    df_bad_periods: DataFrame with problematic periods.
    Plots safety levels 1 and 2 after normalization.
    """
    original_cols = ['source_min', 'target_min', 'source_cv', 'target_cv']
    display_cols = ['Src_min', 'Tgt_min', 'Src_CV', 'Tgt_CV']
    column_mapping = {
        'Src_min': 'Source Minimum',
        'Tgt_min': 'Target Minimum',
        'Src_CV': 'Source Coefficient of Variation',
        'Tgt_CV': 'Target Coefficient of Variation'
    }

    scaler = MinMaxScaler()
    df_scaled = df_bad_periods.copy()
    df_scaled[original_cols] = scaler.fit_transform(df_bad_periods[original_cols])

    df_levels = df_scaled[df_bad_periods['safety_level'].isin([1, 2])].copy()
    df_levels_labels = df_bad_periods[df_bad_periods['safety_level'].isin([1, 2])]

    num_periods = len(df_levels)
    if num_periods == 0:
        print("No level 1 or 2 safety periods found")
        return

    num_cols = min(4, num_periods)
    num_rows = math.ceil(num_periods / num_cols)

    fig = plt.figure(figsize=(5 * num_cols, 5 * num_rows))
    axes = [fig.add_subplot(num_rows, num_cols, i+1, polar=True) for i in range(num_periods)]

    angles = np.linspace(0, 2 * np.pi, len(original_cols), endpoint=False).tolist()
    angles += angles[:1]
    common_ylim = (0, 1)

    level_colors = {
        1: ('#A62020', '#CC6666'),
        2: ('#FF7F0E', '#FFB266')
    }

    for idx in range(num_periods):
        ax = axes[idx]
        values = df_levels.iloc[idx][original_cols].values
        values = np.concatenate((values, [values[0]]))

        level = df_levels_labels.iloc[idx]['safety_level']
        line_color, fill_color = level_colors.get(level, ('#1F77B4', '#ADD8E6'))

        ax.plot(angles, values, linewidth=2, linestyle='solid',
               alpha=0.9, color=line_color)
        ax.fill(angles, values, alpha=0.5, color=fill_color,
               edgecolor="black", linewidth=1.5)

        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(display_cols, fontsize=14)
        ax.set_yticks(np.linspace(common_ylim[0], common_ylim[1], 5))
        ax.set_yticklabels([f"{y:.1f}" for y in np.linspace(common_ylim[0], common_ylim[1], 5)],
                          fontsize=12)
        ax.set_ylim(common_ylim)
        ax.grid(True, linewidth=0.5)

        if 'label' in df_levels_labels.columns:
            ax.set_title(f"{df_levels_labels.iloc[idx]['label'].capitalize()} (Level {level})",
                       fontsize=14,
                       color=line_color,
                       pad=15)

    legend_handles = [Line2D([0], [0],
                     label=f'{short} = {full}',
                     marker='',
                     linestyle='',
                     markersize=0)
                   for short, full in column_mapping.items()]

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.suptitle('Level 1 & 2 Safety-Critical Periods Radar Chart',
                fontsize=18,
                y=0.98)
    plt.savefig('radar_levels_1_2.png', dpi=150, bbox_inches='tight')
    plt.show()

def plot_missed_slots_bins(df_epoch_metrics):
    df_missed_slots_grouped = group_by(df_epoch_metrics,'missed_slots')

    plt.figure(figsize=(10, 6))
    plt.xticks(rotation=45)
    plt.yscale('log')
    bars = plt.bar(df_missed_slots_grouped['missed_slots'],df_missed_slots_grouped['num_att_vals'],color='orange', edgecolor='black')

    for bar, value in zip(bars, df_missed_slots_grouped['num_att_vals']):
        if value > 0:
            plt.text(bar.get_x() + bar.get_width() / 2,value,str(value),ha='center',va='bottom',fontsize=10)

    plt.xlabel('Missed Slots')
    plt.ylabel('Epoch count (log scale)')
    plt.title('Distribution of Epochs by Missed Slots')
    plt.savefig('histogram_missed_slots.png')
    plt.show()

def plot_distribution_time_periods_missed_slots(df_grouped):
    """
    Parameters:
    df_grouped: The name of the epochs dataframe grouped by n number of epochs (depends on granularity)
    """

    last_date = df_grouped.iloc[-1]['date']
    last_date = last_date.strftime('%Y-%m-%d')

    hard_forks = [
        {"start": "2020-12-01", "end": "2021-10-27", "color": "lightpink", "label": "Phase 0"},
        {"start": "2021-10-27", "end": "2022-09-06", "color": "silver", "label": "Altair"},
        {"start": "2022-09-06", "end": "2023-04-12", "color": "lightpink", "label": "Bellatrix"},
        {"start": "2023-04-12", "end": "2024-03-13", "color": "silver", "label": "Capella"},
        {"start": "2024-03-13", "end": last_date, "color": "lightpink", "label": "Deneb"}
    ]
    hard_forks = _clip_eras(hard_forks, df_grouped['date'])

    plt.rcParams.update({'font.size': 11})
    fig, ax1 = plt.subplots()
    fig.set_size_inches(12, 8)
    ax1.plot(df_grouped['date'], df_grouped['total_missed_slots'], color='orange',
             label='Total Missed Slots Values per Half-Day', linewidth=2)
    ax1.plot(df_grouped['date'], df_grouped['missed_slots_cv'], color='blue',
             label='Missed Slots Coefficient of Variation Values', alpha=0.3, linewidth=0.8)

    for i, period in enumerate(hard_forks):
        ax1.axvspan(
            pd.to_datetime(period["start"]),
            pd.to_datetime(period["end"]),
            color=period["color"],
            alpha=0.2
            )
        mid_point = pd.to_datetime(period["start"]) + (pd.to_datetime(period["end"]) - pd.to_datetime(period["start"])) / 2
        ax1.annotate(
            period["label"],
            xy=(mid_point, 0.94 if i % 2 == 0 else 0.89),
            xycoords=('data', 'axes fraction'),
            horizontalalignment='center',
            verticalalignment='center',
            fontsize=10,
            color='black',
            bbox=dict(facecolor='white', alpha=0.7, edgecolor='none', boxstyle='round,pad=0.5'))

    ax1.set_xlim(df_grouped['date'].min() + pd.Timedelta(days=2), df_grouped['date'].max())
    ax1.yaxis.grid(True, linestyle="--", alpha=1)
    ax1.set_ylabel('Missed Slots')
    ax1.set_title('Evolution of Missed Slots per Half-Day Period')
    ax1.axhline(y=np.percentile(df_grouped['total_missed_slots'], 99), color='red',
                linestyle=':', label='99th Percentile')
    ax1.legend(loc='upper left', bbox_to_anchor=(0, -0.08))

    ax2 = ax1.twinx()

    ax2.plot(df_grouped['date'], df_grouped['missed_slots_max'], color='green',
             label='Max Missed Slots Values per Half-Day', alpha=0.6, linewidth=0.8)
    ax2.set_ylabel('Max Missed Slots per Epoch')
    ax2.legend(loc='upper right', bbox_to_anchor=(1, -0.08))

    plt.savefig('half-day-missed-slots-metrics.png', dpi=300, bbox_inches='tight')

    plt.show()

def plot_distribution_liveness_bad_periods(df_liveness_bad_periods, df_liveness_epochs,cv):
    """
    Parameters:
    df_liveness_bad_periods: DataFrame with the problematic periods (high scores)
    df_liveness_epochs: DataFrame with all the epochs
    cv: metric whose CV is shown in the titles (e.g. 'head')
    """
    final_epochs = []

    liveness_colors = {
    1: "#FFF2CC",
    2: "#FFCC00",
    3: "#FF6600",
    4: "#FF0000"
}

    for i, row in df_liveness_bad_periods.iterrows():
        start, end = map(int, row['epoch'].split('-'))
        period_df = df_liveness_epochs[(df_liveness_epochs['epoch'] >= start) & (df_liveness_epochs['epoch'] <= end)]

        head_cv = (period_df['head_correctness'].std() / period_df['head_correctness'].mean()) * 100
        missed_slots_cv = (period_df['missed_slots'].std() / period_df['missed_slots'].mean()) * 100
        missed_slots_ratio = row['average_missed_slots']

        liveness_type = row.get('liveness_type', 5)
        plot_color = liveness_colors.get(liveness_type, "#D3D3D3")

        final_epochs.append({
            "start": start,
            "end": end,
            "head_cv": head_cv,
            "missed_slots_ratio": round(missed_slots_ratio, 2),
            "missed_slots_cv": missed_slots_cv,
            "label": f"period{i+1}",
            "data": period_df,
            "color":plot_color
        })

    num_periods = len(final_epochs)
    cols = 4
    rows = (num_periods + cols - 1) // cols

    fig, axes = plt.subplots(rows, cols, figsize=(14, 20 if rows >= 4 else 5 * rows + 1))
    axes = axes.flatten()

    handles = []
    labels = []

    for idx, (ax, info) in enumerate(zip(axes, final_epochs)):
        event = info['data']

        color = info['color']

        ax.set_facecolor(color)
        ax.patch.set_alpha(0.2)

        line1, = ax.plot(event['epoch'], event['head_correctness'], color='blue', alpha=0.5, label='Correctness Head %')
        ax.set_ylim(50, 100)
        ax.set_title(f"{info['label'].capitalize()}\n Head: {info[f'{cv}_cv']:.2f}% / AMS: {info['missed_slots_ratio']}", fontsize=12, pad=10)
        ax.set_xlabel('')
        ax.tick_params(axis='x', rotation=0, labelsize=10)

        x_ticks = np.linspace(info['start'], info['end'], 4, dtype=int)
        ax.set_xticks(x_ticks)
        ax.set_xticklabels(x_ticks, fontsize=10)

        if idx % cols == 0:
            ax.set_ylabel('Correctness %', fontsize=12)
        else:
            ax.set_ylabel('')
        ax.tick_params(axis='y', labelsize=10)

        ax.grid(True, alpha=0.3)

        ax2 = ax.twinx()
        line2, = ax2.plot(event['epoch'], event['missed_slots'], color='orange', alpha=0.8, label='Missed Slots')
        ax2.set_ylabel('Missed Slots', fontsize=8)
        ax2.tick_params(axis='y', labelsize=10)
        ax2.set_ylim(0, 10)


        if idx % cols == 3:
            ax2.set_ylabel('Missed Slots', fontsize=12)
        else:
            ax2.set_ylabel('')

        if idx == 0:
            handles.extend([line1, line2])
            labels.extend(['Correctness Head %', 'Missed Slots'])


    for ax in axes[num_periods:]:
        ax.set_visible(False)

    handles.append(plt.Line2D([0], [0], color='white',linewidth=0, label='AMS = Average Missed Slots'))
    labels.append('AMS = Average Missed Slots')

    fig.legend(handles, labels, loc='lower center', ncol=3, bbox_to_anchor=(0.5, -0.02))

    fig.tight_layout(rect=[0, 0.0, 1, 0.97])
    plt.suptitle('Epoch-Level Analysis of Half-Day Liveness-Critical Periods',fontsize=16)
    fig.savefig('liveness_critical_periods.png', dpi=300, bbox_inches='tight')

    plt.show()

def plot_liveness_radar_charts_level_3(df_bad_periods):
    """
    Parameters:
    df_bad_periods: DataFrame with problematic periods.
    Only plots liveness level 3 after normalization.
    """

    original_cols = ['head_min', 'head_cv', 'average_missed_slots']
    display_cols = ['Head_min', 'Head_CV', 'AMS']
    column_mapping = {
        'Head_min': 'Head Minimum',
        'Head_CV': 'Head Coefficient of Variation',
        'AMS': 'Average Missed Slots'
    }

    scaler = MinMaxScaler()
    df_scaled = df_bad_periods.copy()
    df_scaled[original_cols] = scaler.fit_transform(df_bad_periods[original_cols])

    df_level3 = df_scaled[df_bad_periods['liveness_level'] == 3].copy()
    df_level3_labels = df_bad_periods[df_bad_periods['liveness_level'] == 3]

    num_periods = len(df_level3)
    if num_periods == 0:
        print("No level 3 liveness periods found")
        return

    num_rows = min(4, num_periods)
    num_cols = math.ceil(num_periods / num_rows)

    fig = plt.figure(figsize=(5 * num_cols, 5 * num_rows + 1))
    axes = [fig.add_subplot(num_rows, num_cols, i+1, polar=True) for i in range(num_periods)]

    angles = np.linspace(0, 2 * np.pi, len(original_cols), endpoint=False).tolist()
    angles += angles[:1]
    common_ylim = (0, 1)

    line_color, fill_color = ('#D1A800', '#E6C400')

    for idx in range(num_periods):
        ax = axes[idx]
        values = df_level3.iloc[idx][original_cols].values
        values = np.concatenate((values, [values[0]]))

        ax.plot(angles, values, linewidth=2, linestyle='solid',
               alpha=0.9, color=line_color)
        ax.fill(angles, values, alpha=0.5, color=fill_color,
               edgecolor="black", linewidth=1.5)

        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(display_cols, fontsize=14)
        ax.set_yticks(np.linspace(common_ylim[0], common_ylim[1], 5))
        ax.set_yticklabels([f"{y:.1f}" for y in np.linspace(common_ylim[0], common_ylim[1], 5)],
                         fontsize=12)
        ax.set_ylim(common_ylim)
        ax.grid(True, linewidth=0.5)

        if 'label' in df_level3_labels.columns:
            ax.set_title(f"{df_level3_labels.iloc[idx]['label'].capitalize()} (Level 3)",
                       fontsize=14,
                       color=line_color,
                       pad=15)

    legend_handles = [Line2D([0], [0],
                           label=f'{short} = {full}',
                           marker='',
                           linestyle='',
                           markersize=0)
                     for short, full in column_mapping.items()]

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.suptitle('Level 3 Liveness-Critical Periods Radar Chart',
                fontsize=18,
                y=0.98)
    plt.savefig('radar_liveness_level3.png', dpi=150, bbox_inches='tight')
    plt.show()

def plot_liveness_radar_charts_level_2_1(df_bad_periods):
    """
    Parameters:
    df_bad_periods: DataFrame with problematic periods.
    Plots liveness levels 1 and 2 after normalization.
    """

    original_cols = ['head_min', 'head_cv', 'average_missed_slots']
    display_cols = ['Head_min', 'Head_CV', 'AMS']
    column_mapping = {
        'Head_min': 'Head Minimum',
        'Head_CV': 'Head Coefficient of Variation',
        'AMS': 'Average Missed Slots'
    }

    level_colors = {
        1: ('#A62020', '#CC6666'),
        2: ('#FF7F0E', '#FFB266'),
        3: ('#D1A800', '#E6C400')
    }

    scaler = MinMaxScaler()
    df_scaled = df_bad_periods.copy()
    df_scaled[original_cols] = scaler.fit_transform(df_bad_periods[original_cols])

    df_levels = df_scaled[df_bad_periods['liveness_level'].isin([1, 2])].copy()
    df_levels_labels = df_bad_periods[df_bad_periods['liveness_level'].isin([1, 2])]

    num_periods = len(df_levels)
    if num_periods == 0:
        print("No level 1 or 2 liveness periods found")
        return

    num_rows = min(5, num_periods)
    num_cols = math.ceil(num_periods / num_rows)

    fig = plt.figure(figsize=(5 * num_cols, 5 * num_rows + 1))
    axes = [fig.add_subplot(num_rows, num_cols, i+1, polar=True) for i in range(num_periods)]

    angles = np.linspace(0, 2 * np.pi, len(original_cols), endpoint=False).tolist()
    angles += angles[:1]
    common_ylim = (0, 1)

    for idx in range(num_periods):
        ax = axes[idx]
        values = df_levels.iloc[idx][original_cols].values
        values = np.concatenate((values, [values[0]]))

        level = df_levels_labels.iloc[idx]['liveness_level']
        line_color, fill_color = level_colors.get(level, ('#1F77B4', '#ADD8E6'))

        ax.plot(angles, values, linewidth=2, linestyle='solid',
               alpha=0.9, color=line_color)
        ax.fill(angles, values, alpha=0.5, color=fill_color,
               edgecolor="black", linewidth=1.5)

        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(display_cols, fontsize=14)
        ax.set_yticks(np.linspace(common_ylim[0], common_ylim[1], 5))
        ax.set_yticklabels([f"{y:.1f}" for y in np.linspace(common_ylim[0], common_ylim[1], 5)],
                         fontsize=12)
        ax.set_ylim(common_ylim)
        ax.grid(True, linewidth=0.5)

        if 'label' in df_levels_labels.columns:
            ax.set_title(f"{df_levels_labels.iloc[idx]['label'].capitalize()} (Level {level})",
                       fontsize=14,
                       color=line_color,
                       pad=15)

    legend_handles = [Line2D([0], [0],
                     label=f'{short} = {full}',
                     marker='',
                     linestyle='',
                     markersize=0)
                   for short, full in column_mapping.items()]


    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.suptitle('Levels 1-2 Liveness-Critical Periods Radar Chart',
                fontsize=18,
                y=0.98)
    plt.savefig('radar_liveness_levels_1-2.png', dpi=150, bbox_inches='tight')
    plt.show()

def plot_liveness_bubble_chart(df_grouped, show_thresholds=True, save_path=None):
    """
    Parameters:
    df_grouped: DataFrame with half-day periods, after liveness_alert_level.
    show_thresholds: Draw the Beacon Alert thresholds on the figure.
    save_path: File name without extension. Saved as .png and .pdf. None to skip saving.
    """
    level_colors = {1: '#A62020', 2: '#FF7F0E', 3: '#D1A800', 4: '#1A9850'}

    plt.figure(figsize=(10, 7))

    for level in [4, 3, 2, 1]:
        subset = df_grouped[df_grouped['liveness_level'] == level]
        plt.scatter(subset['head_min'], subset['head_cv'],
                    s=subset['average_missed_slots'] * 100,
                    c=level_colors[level], alpha=0.7, edgecolors='black', linewidths=0.5,
                    label=f'Level {level} ({len(subset)})')

    if show_thresholds:
        for v in [50, 88]:
            plt.axvline(v, color='grey', linestyle=':', linewidth=1)
        plt.axhline(4.5, color='grey', linestyle=':', linewidth=1)

    level_legend = plt.legend(title='Liveness Beacon Alert Levels', loc='upper right',
                              markerscale=0.6)
    for handle in level_legend.legend_handles:
        handle.set_sizes([60])
    plt.gca().add_artist(level_legend)

    size_handles = [plt.scatter([], [], s=n * 100, c='grey', alpha=0.5, edgecolors='black')
                    for n in [1, 3, 5]]
    plt.legend(size_handles, ['1 missed slot', '3 missed slots', '5 missed slots'],
               title='Average Missed Slots (AMS)', loc='lower left',
               bbox_to_anchor=(0.02, 0.02), labelspacing=1.2, borderpad=0.8)
    plt.xlabel('Minimum Head Correctness (%)', fontsize=12)
    plt.ylabel('Head CV (%)', fontsize=12)
    plt.title('Half-day Periods Distribution according to Head Correctness and AMS', fontsize=13)
    plt.grid(True, linestyle='--', alpha=0.4)
    plt.tight_layout()

    if save_path:
        plt.savefig(f'{save_path}.png', dpi=300, bbox_inches='tight')
        plt.savefig(f'{save_path}.pdf', bbox_inches='tight')


    plt.show()

def plot_safety_scatter(df_grouped, metric='min', show_thresholds=True, save_path=None):
    """
    Parameters:
    df_grouped: DataFrame with all half-day periods, after safety_alert_level.
    metric: 'min' for minimum correctness (Figure 10), 'cv' for CV values (Figure 11).
    show_thresholds: Draw the Beacon Alert thresholds on the figure.
    save_path: File name without extension. Saved as .png and .pdf. None to skip saving.
    """
    level_colors = {
        1: '#A62020',
        2: '#FF7F0E',
        3: '#D1A800',
        4: '#1A9850'
    }

    x_col, y_col = f'source_{metric}', f'target_{metric}'
    if metric == 'min':
        xlabel, ylabel = 'Minimum Source Correctness (%)', 'Minimum Target Correctness (%)'
        title = 'Half-day Periods Distribution according to Minimum Correctness Values'
    else:
        xlabel, ylabel = 'Source CV (%)', 'Target CV (%)'
        title = 'Half-day Periods Distribution according to CV Values'

    plt.figure(figsize=(8, 7))

    # Level 4 first, Level 1 last: critical periods are drawn on top
    for level in [4, 3, 2, 1]:
        subset = df_grouped[df_grouped['safety_level'] == level]
        plt.scatter(subset[x_col], subset[y_col], s=70, c=level_colors[level],
                    alpha=0.8, edgecolors='white', linewidths=0.6,
                    label=f'Level {level} ({len(subset)})')

    if show_thresholds:
        if metric == 'min':
            for v in [100 * 2 / 3, 95]:
                plt.axvline(v, color='grey', linestyle=':', linewidth=1)
                plt.axhline(v, color='grey', linestyle=':', linewidth=1)
        else:
            plt.axvline(3, color='grey', linestyle=':', linewidth=1)
            plt.axhline(3, color='grey', linestyle=':', linewidth=1)

    plt.xlabel(xlabel, fontsize=12)
    plt.ylabel(ylabel, fontsize=12)
    plt.title(title, fontsize=13)
    plt.legend(title='Safety Beacon Alert Levels', loc='upper left' if metric == 'min' else 'upper left')
    plt.grid(True, linestyle='--', alpha=0.4)
    plt.tight_layout()

    if save_path:
        plt.savefig(f'{save_path}.png', dpi=300, bbox_inches='tight')

    plt.show()



def plot_head_min_vs_missed_slots(df_grouped, save_path='half_day_missed-slots_head_comparison'):
    """
    Parameters:
    df_grouped: DataFrame with all half-day periods (head_min, total_missed_slots, date).
    save_path: File name without extension. Saved as .png and .pdf. None to skip saving.
    """
    last_date = df_grouped.iloc[-1]['date'].strftime('%Y-%m-%d')
    hard_forks = [
        {"start": "2020-12-01", "end": "2021-10-27", "color": "lightpink", "label": "Phase 0"},
        {"start": "2021-10-27", "end": "2022-09-06", "color": "silver", "label": "Altair"},
        {"start": "2022-09-06", "end": "2023-04-12", "color": "lightpink", "label": "Bellatrix"},
        {"start": "2023-04-12", "end": "2024-03-13", "color": "silver", "label": "Capella"},
        {"start": "2024-03-13", "end": last_date, "color": "lightpink", "label": "Deneb"}
    ]
    hard_forks = _clip_eras(hard_forks, df_grouped['date'])

    plt.rcParams.update({'font.size': 11})
    fig, ax1 = plt.subplots(figsize=(12, 8))

    ax1.plot(df_grouped['date'], df_grouped['head_min'], color='blue', alpha=0.7,
             linewidth=0.8, label='Minimum Head Correctness')
    ax1.axhline(np.percentile(df_grouped['head_min'], 1), color='red', linestyle='-',
                linewidth=1.2, label='1st Percentile (Minimum Head Correctness)')

    for i, period in enumerate(hard_forks):
        ax1.axvspan(pd.to_datetime(period["start"]), pd.to_datetime(period["end"]),
                    color=period["color"], alpha=0.2)
        mid_point = pd.to_datetime(period["start"]) + (pd.to_datetime(period["end"]) - pd.to_datetime(period["start"])) / 2
        ax1.annotate(period["label"], xy=(mid_point, 0.94 if i % 2 == 0 else 0.89),
                     xycoords=('data', 'axes fraction'), ha='center', va='center',
                     fontsize=10, bbox=dict(facecolor='white', alpha=0.7, edgecolor='none',
                                            boxstyle='round,pad=0.5'))

    ax1.set_ylim(50, 100)
    ax1.set_xlim(df_grouped['date'].min() + pd.Timedelta(days=2), df_grouped['date'].max())
    ax1.set_ylabel('Minimum Head Correctness (%)')
    ax1.yaxis.grid(True, linestyle='--', alpha=0.5)

    ax2 = ax1.twinx()
    ax2.plot(df_grouped['date'], df_grouped['total_missed_slots'], color='orange', alpha=0.8,
             linewidth=0.8, label='Total Missed Slots per Half-Day')
    ax2.axhline(np.percentile(df_grouped['total_missed_slots'], 99), color='red',
                linestyle=':', linewidth=1.2, label='99th Percentile (Total Missed Slots)')
    ax2.set_ylabel('Total Missed Slots per Half-Day')

    corr = df_grouped['head_min'].corr(df_grouped['total_missed_slots'])
    ax1.set_title('Minimum Head Correctness and Total Missed Slots per Half-Day Period')

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper center',
               bbox_to_anchor=(0.5, -0.06), ncol=2)

    if save_path:
        plt.savefig(f'{save_path}.png', dpi=300, bbox_inches='tight')
        plt.savefig(f'{save_path}.pdf', bbox_inches='tight')
    plt.show()


def plot_head_vs_missed_slots_epochs(df_epochs, save_path='head_correctness_missed_slots'):
    """
    Parameters:
    df_epochs: DataFrame with all epochs (date, head_correctness, missed_slots).
    save_path: File name without extension. Saved as .png and .pdf. None to skip saving.
    """
    last_date = df_epochs.iloc[-1]['date'].strftime('%Y-%m-%d')
    hard_forks = [
        {"start": "2020-12-01", "end": "2021-10-27", "color": "lightpink", "label": "Phase 0"},
        {"start": "2021-10-27", "end": "2022-09-06", "color": "silver", "label": "Altair"},
        {"start": "2022-09-06", "end": "2023-04-12", "color": "lightpink", "label": "Bellatrix"},
        {"start": "2023-04-12", "end": "2024-03-13", "color": "silver", "label": "Capella"},
        {"start": "2024-03-13", "end": last_date, "color": "lightpink", "label": "Deneb"}
    ]
    hard_forks = _clip_eras(hard_forks, df_epochs['date'])

    plt.rcParams.update({'font.size': 11})
    fig, ax1 = plt.subplots(figsize=(12, 8))

    ax1.plot(df_epochs['date'], df_epochs['head_correctness'], color='orange',
             linewidth=0.6, label='Head Correctness')
    ax1.axhline(np.percentile(df_epochs['head_correctness'], 1), color='red', linestyle='-',
                linewidth=1.2, label='1st Percentile (Head Correctness)')

    for i, period in enumerate(hard_forks):
        ax1.axvspan(pd.to_datetime(period["start"]), pd.to_datetime(period["end"]),
                    color=period["color"], alpha=0.2)
        mid_point = pd.to_datetime(period["start"]) + (pd.to_datetime(period["end"]) - pd.to_datetime(period["start"])) / 2
        ax1.annotate(period["label"], xy=(mid_point, 0.55 if i % 2 == 0 else 0.50),
                     xycoords=('data', 'axes fraction'), ha='center', va='center',
                     fontsize=10, bbox=dict(facecolor='white', alpha=0.7, edgecolor='none',
                                            boxstyle='round,pad=0.5'))

    ax1.set_ylim(50, 90)
    ax1.set_xlim(df_epochs['date'].min(), df_epochs['date'].max())
    ax1.set_ylabel('Head Correctness (%)')
    ax1.yaxis.grid(True, linestyle='--', alpha=0.5)

    ax2 = ax1.twinx()
    ax2.plot(df_epochs['date'], df_epochs['missed_slots'], color='#5A4FCF', alpha=0.7,
             linewidth=0.6, label='Missed Slots')
    ax2.axhline(np.percentile(df_epochs['missed_slots'], 99), color='red', linestyle=':',
                linewidth=1.2, label='99th Percentile (Missed Slots)')
    ax2.set_ylim(0, 40)
    ax2.set_yticks(range(0, 33, 8))
    ax2.set_ylabel('Missed Slots per Epoch')

    ax1.set_title('Head Correctness and Missed Slots per Epoch')

    legend_handles = [
        Line2D([0], [0], color='orange', linewidth=2.5),
        Line2D([0], [0], color='red', linestyle='-', linewidth=1.5),
        Line2D([0], [0], color='#5A4FCF', linewidth=2.5),
        Line2D([0], [0], color='red', linestyle=':', linewidth=1.5),
    ]
    legend_labels = ['Head Correctness', '1st Percentile (Head Correctness)',
                     'Missed Slots', '99th Percentile (Missed Slots)']
    ax1.legend(legend_handles, legend_labels, loc='upper center',
               bbox_to_anchor=(0.5, -0.06), ncol=2)

    corr = df_epochs['head_correctness'].corr(df_epochs['missed_slots'])
    print(f"Correlation between head correctness and missed slots: {corr:.2f}")

    if save_path:
        plt.savefig(f'{save_path}.png', dpi=300, bbox_inches='tight')
        plt.savefig(f'{save_path}.pdf', bbox_inches='tight')
    plt.show()

def plot_levels_heatmap(df_grouped, save_path='safety_liveness_levels_heatmap'):
    """
    Number of half-day periods for each (liveness level, safety level) pair.
    The color is the normalized distance to the (1, 1) cell (red = both levels severe).

    Parameters:
    df_grouped: DataFrame with all half-day periods, after safety_alert_level and liveness_alert_level.
    save_path: File name without extension. None to skip saving.
    """
    import seaborn as sns

    heatmap_data = df_grouped.groupby(['liveness_level', 'safety_level']).size().unstack(fill_value=0)

    rows, cols = np.meshgrid(heatmap_data.index, heatmap_data.columns, indexing='ij')
    distance_from_1_1 = np.sqrt((rows - 1)**2 + (cols - 1)**2)

    distance_from_1_1 = distance_from_1_1 / distance_from_1_1.max()

    distance_from_1_1 = pd.DataFrame(distance_from_1_1, index=heatmap_data.index, columns=heatmap_data.columns)

    plt.figure(figsize=(8, 6))
    sns.heatmap(distance_from_1_1, annot=heatmap_data, cmap="RdYlGn", fmt="d", linewidths=0.5,cbar=False)

    plt.title("Heatmap Showing Liveness and Safety Levels by Half-Day Time Periods", fontsize=14)
    plt.xlabel("Safety Level", fontsize=12)
    plt.ylabel("Liveness Level", fontsize=12)

    if save_path:
        plt.savefig(f'{save_path}.png', dpi=300, bbox_inches='tight')
    plt.show()


def plot_scores_over_time(df_grouped, save_path='safety_liveness_scores'):
    """
    Safety score (up, red) and liveness score (down, blue) of the half-day periods over time,
    between the first and the last critical period, with the hard-fork eras in the background.

    Parameters:
    df_grouped: DataFrame with all half-day periods, after score_periods.
    save_path: File name without extension. None to skip saving.
    """
    mask = (df_grouped['safety_score'] > 0) | (df_grouped['liveness_score'] > 0)
    first_date = df_grouped.loc[mask, 'date'].min()
    last_date = df_grouped.loc[mask, 'date'].max()

    df_filtered = df_grouped[(df_grouped['date'] >= first_date) & (df_grouped['date'] <= last_date)]

    indices = df_filtered['date']

    fig, ax = plt.subplots(figsize=(10, 6))

    ax.bar(indices, df_filtered['safety_score'], color='red', label='Safety Score',width=1.5)

    ax.bar(indices, -df_filtered['liveness_score'], color='blue', label='Liveness Score',width=1.5)

    ax.axhline(0, color='black', linewidth=1)

    last_date = df_grouped.iloc[-1]['date']
    last_date = last_date.strftime('%Y-%m-%d')

    hard_forks = [
        {"start": "2020-12-01", "end": "2021-10-27", "color": "lightpink", "label": "Phase 0 After Genesis"},
        {"start": "2021-10-27", "end": "2022-09-06", "color": "silver", "label": "Altair"},
        {"start": "2022-09-06", "end": "2023-04-12", "color": "lightpink", "label": "Bellatrix The Merge"},
        {"start": "2023-04-12", "end": "2024-03-13", "color": "silver", "label": "Capella"},
        {"start": "2024-03-13", "end": last_date, "color": "lightpink", "label": "Deneb"}
    ]
    hard_forks = _clip_eras(hard_forks, df_filtered['date'])

    for i, period in enumerate(hard_forks):
        ax.axvspan(
            pd.to_datetime(period["start"]),
            pd.to_datetime(period["end"]),
            color=period["color"],
            alpha=0.2
        )
        mid_point = pd.to_datetime(period["start"]) + (pd.to_datetime(period["end"]) - pd.to_datetime(period["start"])) / 2
        offset_y = -20 if i % 2 == 0 else 20
        ax.annotate(
            period["label"],
            xy=(mid_point, ax.get_ylim()[1] * 0.85),
            xycoords='data',
            horizontalalignment='center',
            verticalalignment='center',
            fontsize=7,
            color='black',
            bbox=dict(facecolor='white', alpha=0.7, edgecolor='none', boxstyle='round,pad=0.5'),
            xytext=(0, offset_y),
            textcoords='offset points'
            )

    plt.xticks(rotation=90)
    plt.ylabel("Score")
    plt.xlabel("Date")
    plt.title("Comparison of Safety and Liveness Scores Over Time")

    ax.legend()
    if save_path:
        plt.savefig(f'{save_path}.png', dpi=300, bbox_inches='tight')
    plt.show()


def plot_levels_over_time(df_grouped, save_path='safety_liveness_levels'):
    """
    Safety level (above the axis) and liveness level (below the axis) of every half-day period.
    Periods with the same safety and liveness level are drawn in red.

    Parameters:
    df_grouped: DataFrame with all half-day periods, after safety_alert_level and liveness_alert_level.
    save_path: File name without extension. None to skip saving.
    """
    indices = df_grouped.epoch
    safety = df_grouped['safety_level']
    liveness = df_grouped['liveness_level']
    liveness_points = -df_grouped['liveness_level']

    colors = np.where(safety == liveness, 'red', 'black')
    colors_liveness = np.where(safety == liveness, 'red', 'black')

    fig, ax = plt.subplots(figsize=(12, 6))

    ax.scatter(indices, safety, color=colors, label='Safety Level', alpha=1)
    ax.scatter(indices, liveness_points, color=colors_liveness, label='Liveness Level', alpha=1)

    ax.spines['bottom'].set_position(('data', 0))
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)

    ax.set_ylim(-4.5, 4.5)

    xticks_positions = indices[::150]
    xticks_labels = xticks_positions.astype(str)

    plt.xticks(xticks_positions, xticks_labels, rotation=45)

    plt.xlabel("Epochs")
    plt.ylabel("Level")
    plt.title("Comparison of Safety and Liveness Levels Over Time")

    ax.legend()
    if save_path:
        plt.savefig(f'{save_path}.png', dpi=300, bbox_inches='tight')
    plt.show()
