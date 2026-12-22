from os.path import getctime, dirname, basename, split
from pandas import DataFrame

from utilities import db_labeler

def append_target(cur, target, mode, table = "intStdTargets"):
    if table == "intStdTargets":
        label = "is"
    elif table == "posCtrlTargets":
        label = "pos"
    else:
        label = "endo"
    if table == "posCtrlTargets":
        insert_query = f"INSERT INTO {table} (id, chemical_name, analytical_mode, ref_mz, ref_label_mz, ref_time, adduct) VALUES (?, ?, ?, ?, ?, ?, ?)"
        data_tuple = (db_labeler(label, target["num"]), target["name"], mode, target["mz"], target["label_mz"], target["time"], target["adduct"])
    else:
        insert_query = f"INSERT INTO {table} (id, chemical_name, analytical_mode, ref_mz, ref_time, adduct) VALUES (?, ?, ?, ?, ?, ?)"
        data_tuple = (db_labeler(label, target["num"]), target["name"], mode, target["mz"], target["time"], target["adduct"])
    cur.execute(insert_query, data_tuple)

def append_study(cur, studyID, path, m_number, principal_investigator):
    insert_query = f"INSERT INTO study (id, path, m_number, principal_investigator) VALUES (?, ?, ?, ?)"
    data_tuple = (studyID, path, m_number, principal_investigator)
    cur.execute(insert_query, data_tuple)

def append_sampleQC(cur, sampleID, studyID, batch_num, path, sample_name, sample_type, mode, scans, tic, replacement):
    insert_query = f"INSERT INTO sampleQC (studyID, batchNum, sampleID, replacement, file_name, sample_name, sample_type, analytical_mode, scans, tic, create_time) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
    data_tuple = (studyID, batch_num, sampleID, replacement, basename(path), sample_name, sample_type, mode, scans, tic, getctime(path))
    cur.execute(insert_query, data_tuple)

def append_matches(cur, sampleID, studyID, batch_num, replacement, match_table: DataFrame):
    targetID_label = match_table.columns[0]
    if targetID_label == "isTargetID":
        table = "intStdMatches"
        print(sampleID, match_table)
    elif targetID_label == "endogTargetID":
        table = "endogMatches"
        print(sampleID, match_table)
    for row in match_table.index:
        print(row)
        insert_query = f"INSERT INTO {table} (studyID, batchNum, sampleID, replacement, {targetID_label}, mz, time, intensity, mass_error, apex_intensity, time_error) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
        data_tuple = ( studyID, batch_num, sampleID, replacement, match_table.loc[row, targetID_label], match_table.loc[row, "mz"], match_table.loc[row, "time"],
                      match_table.loc[row, "intensity"], match_table.loc[row, "mass_error"], match_table.loc[row, "apex_intensity"],
                      match_table.loc[row, "time_error"])
        cur.execute(insert_query, data_tuple)

def append_studyQC(cur, studyID, batch_num, qstd_qc):
    for mode in qstd_qc:
        for qstd in qstd_qc[mode]["qc"]["sample_replicability"]:
            insert_query = f"INSERT INTO batchQC (studyID, number, refType, refNum, analytical_mode, num_peaks, num_peaks_2_reps, num_peaks_3_reps, pairwiseR_1, pairwiseR_2, pairwiseR_3, featureCV_q0, featureCV_q1, featureCV_q2, featureCV_q3, featureCV_q4, eic_path) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
            data_tuple = (studyID, batch_num, "Qstd4", qstd, mode, qstd_qc[mode]["qc"]["peak_numbers"][qstd][0], qstd_qc[mode]["qc"]["peak_numbers"][qstd][1], qstd_qc[mode]["qc"]["peak_numbers"][qstd][2],
                          qstd_qc[mode]["qc"]["sample_replicability"][qstd][0], qstd_qc[mode]["qc"]["sample_replicability"][qstd][1], qstd_qc[mode]["qc"]["sample_replicability"][qstd][2],
                          qstd_qc[mode]["qc"]["feature_replicability"][qstd][0], qstd_qc[mode]["qc"]["feature_replicability"][qstd][1], qstd_qc[mode]["qc"]["feature_replicability"][qstd][2],
                          qstd_qc[mode]["qc"]["feature_replicability"][qstd][3], qstd_qc[mode]["qc"]["feature_replicability"][qstd][4], qstd_qc[mode]["eic_path"])
            cur.execute(insert_query, data_tuple)

def get_sample_studyID(cur, sample_path):
    dir_path = dirname(sample_path)
    study_path = split(dir_path)[0]
    cur.execute(f"SELECT id FROM study WHERE path = '{study_path}'")
    result = cur.fetchall()
    print(result)
    return result[0][0]