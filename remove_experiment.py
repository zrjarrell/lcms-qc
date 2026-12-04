def remove_experiment(con, cur, experimentID):
    cur.execute(f"DELETE FROM experiment WHERE id = '{experimentID}'")
    cur.execute(f"DELETE FROM intStdMatches WHERE sampleID IN (SELECT id FROM sampleQC WHERE experimentID = '{experimentID}')")
    cur.execute(f"DELETE FROM posCtrlMatches WHERE sampleID IN (SELECT id FROM sampleQC WHERE experimentID = '{experimentID}')")
    cur.execute(f"DELETE FROM sampleQC WHERE experimentID = '{experimentID}'")
    cur.execute(f"DELETE FROM experimentQC WHERE id = '{experimentID}'")
    con.commit()