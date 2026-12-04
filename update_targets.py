#To be run as a script. Expected that new targets have a 'num' assigned.

import json, sqlite3
import pandas as pd

from db_amending import append_target

config = json.load(open("config.json"))

con = sqlite3.connect("./db/qc_results.db")
cur = con.cursor()

def update_targets(config_key, db_table):
    target_table = pd.read_sql_query(f'SELECT * FROM {db_table}', con)
    config_targets = config[config_key]
    last_id = 0
    for id in target_table.id:
        if int(id[3:]) > last_id:
            last_id = int(id[3:])
    for mode in config_targets:
        subset = config_targets[mode]
        for target in subset:
            if target['num'] > last_id:
                print(target)
                append_target(cur, target, mode, db_table)
    con.commit()

update_targets('internalStd_targets', 'intStdTargets')
update_targets('positiveControl_targets', 'posCtrlTargets')

pd.read_sql_query('SELECT * FROM intStdTargets', con)
print('\n')
pd.read_sql_query('SELECT * FROM posCtrlTargets', con)
print('\n\n')

input("Targets have been updated.")