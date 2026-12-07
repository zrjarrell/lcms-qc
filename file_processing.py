import sqlite3, subprocess, re, json
import pandas as pd
from os.path import basename, dirname, split
from os import listdir
from shutil import rmtree
import opentfraw
from copy import deepcopy

from raw_manipulation import convert_mzxml
from target_matching import match_targets
from replicate_inspection import check_qstd_replicability
from build_eics import build_eics_qstd
from utilities import db_labeler, get_next_id
from db_amending import append_study, get_sample_studyID, append_sampleQC, append_matches, append_studyQC

con = sqlite3.connect("./db/qc_results.db", check_same_thread=False)
cur = con.cursor()

def new_study_to_db(path: str, m_number: str, principal_investigator: str):
    next_id_num = get_next_id(cur, 'study')
    studyID = db_labeler("study", next_id_num)
    append_study(cur, studyID, path, m_number, principal_investigator)
    con.commit()

def process_file(path: str, ref_std_label: str):
    sample_type, sample_name = determine_type(path, ref_std_label)
    print(f"{sample_type}: {sample_name}")
    batch_num = find_batch(path)
    sampleID, studyID = process_sample(path, batch_num, sample_name, sample_type)
    if sample_type == "qstd":
        convert_mzxml(path)
    if check_end_of_batch(sample_name):
        qstd_qc = process_qstds(dirname(path), studyID)
        append_studyQC(cur, studyID, batch_num, qstd_qc)
        try:
            rmtree(dirname(path) + "/qc")
        except:
            pass
    con.commit()
    return check_end_of_study(path)

def process_qstds(batch_dirname, studyID):
    feature_tables = xcms_extract_qstds(batch_dirname)
    for mode in feature_tables:
        ft = pd.read_csv(feature_tables[mode]["path"])
        feature_tables[mode]["qc"] = check_qstd_replicability(ft, mode)
        print(feature_tables)
        feature_tables[mode]["eic_path"] = build_eics_qstd(studyID, ft, feature_tables[mode]["path"], mode)
    return feature_tables

def xcms_extract_qstds(batch_dirname):
    methods = listdir(batch_dirname + "/qc/mzxml")
    feature_tables = {}
    for method in methods:
        qstds_path = batch_dirname + "/qc/mzxml/" + method
        command = f"Rscript xcms_runscript.R {qstds_path} True"
        subprocess.run(command, stdout=subprocess.PIPE)
        feature_tables[method] = {}
        feature_tables[method]["path"] = qstds_path + "/featuretable.csv"
    return feature_tables

def process_sample(path: str, batch_num: int, sample_name: str, sample_type: str):
    intStdMatch_table, scans, tic = match_targets(path)
    endogMatch_table, _, _ = match_targets(path, "endogenous")
    print("made it 1")
    next_id_num = get_next_id(cur, 'sampleQC')
    print("made it 2")
    sampleID = db_labeler("samp", next_id_num)
    print("made it 3")
    studyID = get_sample_studyID(cur, path)
    print("made it 4")
    append_sampleQC(cur, sampleID, studyID, batch_num, path, sample_name, sample_type, scans, tic)
    print("made it 5")
    append_matches(cur, sampleID, intStdMatch_table)
    append_matches(cur, sampleID, endogMatch_table)
    print("made it 6")
    #con.commit()
    return sampleID, studyID

def process_positive(path: str, sampleID: str):
    match_table, _scans, _tic = match_targets(path, "positives")
    append_matches(cur, sampleID, match_table)
    #con.commit()

def determine_type(path: str, ref_std_label: str):
    raw_file = opentfraw.Rawfile(path)
    sample_name = deepcopy(raw_file.sample_info["id"])
    if ref_std_label in sample_name:
        sample_type = "qstd"
    if sample_name[0:4].lower() == "nist":
        sample_type = "nist"
    else:
        sample_type = "experimental"
    return sample_type, sample_name

def find_batch(path: str):
    dirname = os.path.dirname(path)
    batch_folder = os.path.split(dirname)[1]
    try:
        batch_num = int(batch_folder.split('batch')[1])
    except (ValueError, TypeError, IndexError):
        print(f"No batch folder found for {path}.")
        batch_num = 9999
    return batch_num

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
