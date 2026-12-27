import sqlite3, json

from utilities import mkdir_if_not
from db_amending import append_target

#create initial empty db tables
def make_db_tables(con, cur):
    cur.execute("CREATE TABLE study(studyID TINYTEXT PRIMARY KEY, path TEXT NOT NULL, m_number TINYTEXT, principal_investigator TINYTEXT)")
    cur.execute("CREATE TABLE batches(studyID TINYTEXT NOT NULL, batchNum SMALLINT NOT NULL, path TEXT NOT NULL, CONSTRAINT study_batch PRIMARY KEY (studyID, number))")
    cur.execute("CREATE TABLE batchQC(studyID TINYTEXT NOT NULL, batchNum SMALLINT NOT NULL, ref_type TINYTEXT NOT NULL, ref_num TINYINT NOT NULL, analytical_mode TINYTEXT NOT NULL, num_peaks MEDIUMINT NOT NULL, num_peaks_2_reps MEDIUMINT NOT NULL, num_peaks_3_reps MEDIUMINT NOT NULL, pairwiseR_1 REAL NOT NULL, pairwiseR_2 REAL NOT NULL, pairwiseR_3 REAL NOT NULL, featureCV_q0 REAL NOT NULL, featureCV_q1 REAL NOT NULL, featureCV_q2 REAL NOT NULL, featureCV_q3 REAL NOT NULL, featureCV_q4 REAL NOT NULL, eic_path TINYTEXT NOT NULL, CONSTRAINT study_batch_ref_num_mode PRIMARY KEY (studyID, number, ref_type, ref_num, analytical_mode))")
    cur.execute("CREATE TABLE sampleQC(studyID TINYTEXT NOT NULL, batchNum SMALLINT NOT NULL, sampleID TINYTEXT NOT NULL, replacement SMALLINT NOT NULL, file_name TINYTEXT NOT NULL, sample_name TINYTEXT NOT NULL, sample_type TINYTEXT NOT NULL, analytical_mode TINYTEXT NOT NULL, scans SMALLINT NOT NULL, tic REAL NOT NULL, create_time REAL NOT NULL, CONSTRAINT study_batch_sample_replacement PRIMARY KEY (studyID, batchNum, sampleID, replacement))")
    cur.execute("CREATE TABLE intStdTargets(targetID TINYTEXT PRIMARY KEY, chemical_name TINYTEXT NOT NULL, analytical_mode TINYTEXT NOT NULL, ref_mz REAL NOT NULL, ref_time REAL NOT NULL, adduct TINYTEXT NOT NULL)")
    cur.execute("CREATE TABLE endogTargets(targetID TINYTEXT PRIMARY KEY, chemical_name TINYTEXT NOT NULL, analytical_mode TINYTEXT NOT NULL, ref_mz REAL NOT NULL, ref_time REAL NOT NULL, adduct TINYTEXT NOT NULL)")
    cur.execute("CREATE TABLE intStdMatches(studyID TINYTEXT NOT NULL, batchNum SMALLINT NOT NULL, sampleID TINYTEXT NOT NULL, replacement SMALLINT NOT NULL, targetID TINYTEXT NOT NULL, mz REAL NOT NULL, time REAL NOT NULL, intensity REAL NOT NULL, mass_error REAL NOT NULL, apex_intensity REAL NOT NULL, time_error REAL NOT NULL, CONSTRAINT study_batch_sample_replacement_target PRIMARY KEY (studyID, batchNum, sampleID, replacement, targetID))")
    cur.execute("CREATE TABLE endogMatches(studyID TINYTEXT NOT NULL, batchNum SMALLINT NOT NULL, sampleID TINYTEXT NOT NULL, replacement SMALLINT NOT NULL, targetID TINYTEXT NOT NULL, mz REAL NOT NULL, time REAL NOT NULL, intensity REAL NOT NULL, mass_error REAL NOT NULL, apex_intensity REAL NOT NULL, time_error REAL NOT NULL, CONSTRAINT study_batch_sample_replacement_target PRIMARY KEY (studyID, batchNum, sampleID, replacement, targetID))")
    con.commit()

def populate_targets(cur, targets, table):
    for mode in targets:
        for target in targets[mode]:
            append_target(cur, target, mode, table)
    #import targets already in config.json

config = json.load(open("config.json"))

mkdir_if_not("./db")
mkdir_if_not("./db/eics")

con = sqlite3.connect("./db/qc_results.db")
cur = con.cursor()

make_db_tables(con, cur)

populate_targets(cur, config["internalStd_targets"], "intStdTargets")
populate_targets(cur, config["endogenous_targets"], "endogTargets")
con.commit()
