import os

def mkdir_if_not(dirpath):
    if os.path.exists(dirpath):
        pass
    else:
        dirpath = os.path.normpath(dirpath)
        os.mkdir(dirpath)

#returns all files in dirpath and all files in immediate subdirectories of dirpath
def listdir_recursive1(dirpath):
    files = []
    toplevel_items = os.listdir(dirpath)
    for item in toplevel_items:
        item_path = os.path.join(dirpath, item)
        if os.path.isdir(item_path):
            subfiles = os.listdir(item_path)
            subfiles = [os.path.join(item_path, file) for file in subfiles]
            files += subfiles
        else:
            files += [item_path]
    return files

def check_file_sequence(filename):
    try:
        file_num = int(filename[-5])
        if file_num % 2 == 1:
            return "hilicpos"
        else:
            return "c18neg"
    except:
        return "error"

def db_labeler(prefix: str, num: int, length: int = 8):
    num = str(num)
    return prefix + "0" * (length - len(num)) + num

def get_next_id(cur, table, studyID="none"):
    if table == "study":
        label = "study"
        cur.execute(f"SELECT id FROM {table}")
    elif table == "sampleQC":
        label = "samp"
        cur.execute(f"SELECT id FROM {table} WHERE studyID = '{studyID}'")
    rows = cur.fetchall()
    if len(rows) == 0:
        return 1
    else:
        ids = [row[0] for row in rows]
        nums = [int(id.split(label)[1]) for id in ids]
        return max(nums) + 1
