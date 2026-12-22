import json
import numpy as np
import pandas as pd
from statistics import mean, median
from copy import deepcopy

config = json.load(open("config.json"))

def impute_missing(df):
    df = df.replace(0, np.nan)
    nz_means = df.mean(axis=1)
    for col in df.columns:
        df[col] = df[col].fillna(nz_means)
    return df

def check_qstd_replicability(ft, mode):
    replicate_stats = {}
    ft = ft.iloc[:,8:]
    num_obs = len(ft.columns) // 3
    replicates = []
    for i in range(0, num_obs):
        replicates += [[ft.columns[i*3], ft.columns[i*3 + 1], ft.columns[i*3 + 2]]]
    replicate_stats["sample_replicability"] = evaluate_qstd_correlation(ft, replicates)
    replicate_stats["feature_replicability"] = evaluate_qstd_cvs(ft, replicates)
    replicate_stats["peak_numbers"] = check_qstd_peak_num(ft, replicates)
    return replicate_stats

def check_qstd_peak_num(ft, replicates):
    detects = {}
    counter = 1
    for rep_set in replicates:
        rep_ints = deepcopy(ft[rep_set])
        above_zero = rep_ints.iloc[:, 0:3] > 0
        count = []
        for row in above_zero.index:
            count += [sum(above_zero.loc[row, :])]
        num_peaks = len([x for x in count if x > 0])
        num_peaks_2_reps = len([x for x in count if x > 1])
        num_peaks_3_reps = len([x for x in count if x > 2])
        detects[str(counter)] = [num_peaks, num_peaks_2_reps, num_peaks_3_reps]
        counter += 1
    return detects

def evaluate_qstd_correlation(ft, replicates):
    correlations = {}
    counter = 1
    for rep_set in replicates:
        correlation_set = []
        rep_ints = deepcopy(ft[rep_set])
        rep_ints = rep_ints.replace(0, np.nan)
        corr_matrix = rep_ints.corr(method="pearson")
        for row in range(1, len(rep_set)):
            for col in range(0, row):
                correlation_set += [float(corr_matrix.iloc[row, col])]
        correlations[str(counter)] = correlation_set
        #order of pairwise comparisons is 0) A_vs_B, 1) A_vs_C, & 2) B_vs_C
        counter += 1
    return correlations

def evaluate_qstd_cvs(ft, replicates, min_pres = 0.6):
    feature_cvs = pd.DataFrame(data={"good_samples": len(ft) * [0]})
    for rep_set in replicates:
        rep_ints = deepcopy(ft[rep_set])
        reps = deepcopy(rep_ints)
        #calculating percent of triplicate with measured intensity
        reps.loc[:, "percent_pres"] = rep_ints.astype(bool).sum(axis=1) / len(rep_ints.columns)
        #if missing value, replaced with mean
        rep_ints = impute_missing(rep_ints)
        #calculate cv for rep
        reps.loc[:, "cv"] = rep_ints.std(axis=1) / rep_ints.mean(axis=1)
        #determines if sample was 'good'
        reps.loc[:, "good_sample"] = reps["percent_pres"] > min_pres
        #if not a good sample, sets cv to 'NA'
        reps["cv"] = np.where(reps["good_sample"] == False, np.nan, reps["cv"])
        feature_cvs.loc[:, rep_set[0]] = reps["cv"]
        feature_cvs["good_samples"] = feature_cvs["good_samples"] + reps["good_sample"]
    cvs = {}
    for counter in range(1, len(feature_cvs.columns)):
        quantiles = feature_cvs.iloc[:, counter].quantile([0, 0.25, 0.5, 0.75, 1])
        quantiles = [float(quantile) for quantile in quantiles]
        cvs[str(counter)] = quantiles
    return cvs