import sqlite3, subprocess, re, json
import pandas as pd
from os.path import basename, dirname, split
from os import listdir, remove
from shutil import rmtree
import opentfraw
from copy import deepcopy

from raw_manipulation import convert_mzxml
from target_matching import match_targets
from replicate_inspection import check_qstd_replicability
from build_eics import build_eics_qstd
from utilities import db_labeler, get_next_id, check_file_sequence
from db_amending import append_study, get_sample_studyID, append_sampleQC, append_matches, append_studyQC, append_batches

con = sqlite3.connect("./db/qc_results.db", check_same_thread=False)
cur = con.cursor()

plate_log_path = "./plate_log.json"

def new_study_to_db(path: str, m_number: str, principal_investigator: str):
    next_id_num = get_next_id(cur, 'study')
    studyID = db_labeler("study", next_id_num)
    append_study(cur, studyID, path, m_number, principal_investigator)
    con.commit()

def process_file(path: str, ref_std_label: str):
    sample_type, sample_name = determine_type(path, ref_std_label)
    print(f"{sample_type}: {sample_name}")
    batch_num = find_batch(path)
    sampleID, studyID, mode = process_sample(path, batch_num, sample_name, sample_type)
    check_if_new_batch(path, batch_num, studyID)
    if sample_type == "qstd":
        convert_mzxml(path, mode)
    if check_end_of_batch(sample_name):
        qstd_qc = process_qstds(dirname(path), studyID, batch_num)
        append_studyQC(cur, studyID, batch_num, qstd_qc)
        try:
            rmtree(dirname(path) + "/qc")
        except Exception as e:
            print(f"Failed to remove batch QC dir: {e}")
    con.commit()
    return check_end_of_study(sample_name)

def process_qstds(batch_dirname, studyID, batch_num):
    feature_tables = xcms_extract_qstds(batch_dirname, studyID, batch_num)
    for mode in feature_tables:
        ft = pd.read_csv(feature_tables[mode]["path"])
        feature_tables[mode]["qc"] = check_qstd_replicability(ft, mode)
        print(feature_tables)
        feature_tables[mode]["eic_path"] = build_eics_qstd(studyID, ft, feature_tables[mode]["path"], mode)
    return feature_tables

def xcms_extract_qstds(batch_dirname, studyID, batch_num):
    last_replacements = get_last_qstd_replacement(studyID, batch_num)               ###################untested code, as are lines 60-64
    methods = listdir(batch_dirname + "/qc/mzxml")
    feature_tables = {}
    for method in methods:
        qstds_path = batch_dirname + "/qc/mzxml/" + method
        mzxmls = listdir(qstds_path)
        mzxmls = [name.split('.')[0] for name in mzxmls]
        for mzxml in mzxmls:
            if mzxml not in last_replacements:
                os.remove(qstds_path + "/" + mzxml + ".mzXML")
        command = f"Rscript xcms_runscript.R {qstds_path} True"
        subprocess.run(command, stdout=subprocess.PIPE)
        feature_tables[method] = {}
        feature_tables[method]["path"] = qstds_path + "/featuretable.csv"
    return feature_tables

def get_last_qstd_replacement(studyID, batch_num):
    last_replacements = pd.read_sql_query(f"SELECT file_name, MAX(replacement) FROM sampleQC WHERE studyID = '{studyID}' AND batch_num = '{batch_num}' AND sample_type = 'qstd' GROUP BY sampleID ", con)
    last_replacements = last_replacements["file_name"].values.tolist()
    return [name.split('.')[0] for name in last_replacements]
    


def process_sample(path: str, batch_num: int, sample_name: str, sample_type: str):
    studyID = get_sample_studyID(cur, path)
    print("made it 1")
    sampleID, replacement, mode = determine_sample_sequence(path, studyID)
    print("made it 2")
    intStdMatch_table, scans, tic = match_targets(path, mode=mode)
    endogMatch_table, _, _ = match_targets(path, mode=mode, target_set="endogenous")
    print("made it 3")
    append_sampleQC(cur, sampleID, studyID, batch_num, path, sample_name, sample_type, mode, scans, tic, replacement)
    print("made it 4")
    append_matches(cur, sampleID, studyID, batch_num, replacement, intStdMatch_table)
    append_matches(cur, sampleID, studyID, batch_num, replacement, endogMatch_table)
    print("made it 5")
    return sampleID, studyID, mode

def process_positive(path: str, sampleID: str):
    match_table, _scans, _tic = match_targets(path, "positives")
    append_matches(cur, sampleID, match_table)
    #con.commit()

def determine_type(path: str, ref_std_label: str):
    raw_file = opentfraw.RawFile(path)
    sample_name = deepcopy(raw_file.sample_info["id"])
    if ref_std_label in sample_name:
        sample_type = "qstd"
    elif sample_name[0:4].lower() == "nist":
        sample_type = "nist"
    else:
        sample_type = "experimental"
    return sample_type, sample_name

def find_batch(path: str):
    dir_name = dirname(path)
    batch_folder = split(dir_name)[1]
    try:
        batch_num = int(batch_folder.split('batch')[1])
    except (ValueError, TypeError, IndexError):
        print(f"No batch folder found for {path}.")
        batch_num = 9999
    return batch_num

def check_if_new_batch(path: str, batch_num: int, studyID: str):
    batch_path = dirname(path)
    cur.execute(f"SELECT batchNum FROM batches WHERE path = '{batch_path}'")
    result = cur.fetchall()
    if len(result) == 0:
        append_batches(studyID, batch_num, path)

def check_end_of_batch(sample_name):
    match_endQstd = re.search(r'q4June2022_\d*[f]\d*_6', sample_name)
    match_endNist = re.search(r'nist2_6', sample_name)
    ###below here, if either of these patterns are in the sample_name, check if either this is the last entry in the plate_log
    #or if the next entry is in a different subdir. If so, return 'True'. Not a perfect fix, this will have a bug that is unlikely to happen.
    if (match_endQstd is not None) or (match_endNist is not None):
        plate_log = json.load(open(plate_log_path))
        if len(plate_log["raw_queue"]) < 2 or dirname(plate_log["raw_queue"][-1]) != dirname(plate_log["raw_queue"][-2]):
            return True
    return False

def check_end_of_study(sample_name):
    match_endNist = re.search(r'nist2_6', sample_name)
    if (match_endNist is not None):
        return True
    else:
        return False

def determine_sample_sequence(path, studyID):
    file_name = basename(path)
    #detects if this file was a replacement with a timestamp in name
    match_repeat = re.search(r'.*_\d{14}.raw', file_name)
    if match_repeat is not None:
        #removes timestamp from replacement files that were run
        simple_file_name = "_".join(file_name.split("_")[:-1]) + ".raw"
    else:
        simple_file_name = file_name
    #pulls sample # from end of file_name
    sample_num = int(simple_file_name.split("_")[-1].split(".")[0])
    sampleID = db_labeler("samp", sample_num)
    mode = check_file_sequence(simple_file_name)
    cur.execute(f"SELECT sampleID FROM sampleQC WHERE studyID = '{studyID}' AND sampleID = '{sampleID}'")
    rows = cur.fetchall()
    replacement = len(rows)
    return sampleID, replacement, mode