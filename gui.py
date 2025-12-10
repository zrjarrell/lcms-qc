from nicegui import ui, app
import pandas as pd
import plotly.graph_objects as go
import sqlite3, os
from datetime import datetime
from math import sqrt
from time import mktime

con = sqlite3.connect("./db/qc_results.db")

experiments = pd.read_sql("SELECT * FROM experiment", con)
experiments["dirname"] = experiments["path"].str[20:]

exp_dict = {}
for i in experiments.index:
    exp_dict[experiments.loc[i, "id"]] = f"{experiments.loc[i, 'id']}: {experiments.loc[i, 'dirname']}"

today = datetime.today().strftime('%Y-%m-%d')
earliest_date = datetime.fromtimestamp(pd.read_sql("SELECT MIN(start_time) FROM experiment", con).iloc[0,0]).strftime('%Y-%m-%d')
initial_range = f"{earliest_date} - {today}"

app.add_static_files("/db", "db")

def get_replicability(id, mode):
    experimentqc = pd.read_sql(f"SELECT * FROM experimentQC WHERE experimentID='{id}' AND analytical_mode='{mode}'", con)
    fig_cv = go.Figure()
    fig_cv.add_trace(go.Box(q1=experimentqc["featureCV_q1"], median=experimentqc["featureCV_q2"],
                    q3=experimentqc["featureCV_q3"], lowerfence=experimentqc["featureCV_q0"],
                    upperfence=experimentqc["featureCV_q4"], x=["Qstd1", "Qstd2"],
                    name="Qstd Feature CV Distribution"))
    fig_cv.update_yaxes(title_text="Feature replicate CV")
    fig_featnum = go.Figure(data=[
        go.Bar(name="Single observation", x=["Qstd 1", "Qstd 2"], y=[experimentqc.loc[0, "num_peaks"], experimentqc.loc[1, "num_peaks"]]),
        go.Bar(name="Duplicated", x=["Qstd 1", "Qstd 2"], y=[experimentqc.loc[0, "num_peaks_2_reps"], experimentqc.loc[1, "num_peaks_2_reps"]]),
        go.Bar(name="Triplicated", x=["Qstd 1", "Qstd 2"], y=[experimentqc.loc[0, "num_peaks_3_reps"], experimentqc.loc[1, "num_peaks_3_reps"]])
    ])
    fig_featnum.update_yaxes(title_text="Number of features")
    fig_pairwise = go.Figure(data=[
        go.Bar(name="1-vs-2", x=["Qstd 1", "Qstd 2"], y=[experimentqc.loc[0, "pairwiseR_1"], experimentqc.loc[1, "pairwiseR_1"]]),
        go.Bar(name="1-vs-3", x=["Qstd 1", "Qstd 2"], y=[experimentqc.loc[0, "pairwiseR_2"], experimentqc.loc[1, "pairwiseR_2"]]),
        go.Bar(name="2-vs-3", x=["Qstd 1", "Qstd 2"], y=[experimentqc.loc[0, "pairwiseR_3"], experimentqc.loc[1, "pairwiseR_3"]])
    ])
    fig_pairwise.update_yaxes(title_text="Pairwise Pearson correlation of replicates")
    figs = {"cv": fig_cv, "featnum": fig_featnum, "pairwise": fig_pairwise}
    for key in figs:
        figs[key].update_layout(margin={'t':0,'l':0,'b':0,'r':0}, legend=dict(yanchor="bottom",y=0.01,xanchor="right",x=0.99))
    return figs

def get_metadata(id, mode):
    ctime = datetime.fromtimestamp(pd.read_sql(f"SELECT start_time FROM experiment WHERE id='{id}'", con).iloc[0,0])
    path = pd.read_sql(f"SELECT path FROM experiment WHERE id='{id}'", con).iloc[0, 0]
    eics = pd.read_sql(f"SELECT eic_path FROM experimentQC WHERE experimentID='{id}' AND analytical_mode='{mode}'", con).iloc[0,0]
    return {"run_date": ctime, "path": path, "eics": eics}

def get_scanstats(id, mode):
    scans = pd.read_sql(f"SELECT scans FROM sampleQC WHERE experimentID='{id}' AND analytical_mode='{mode}'",con)
    mean = int(scans.mean().iloc[0])
    stdev = int(scans.std().iloc[0]/sqrt(len(scans)))
    return str(mean) + " ± " + str(stdev)

def get_tics(id, mode):
    tics = pd.read_sql(f"SELECT * FROM sampleQC WHERE experimentID='{id}' AND analytical_mode='{mode}'", con)
    tic_fig = go.Figure([go.Bar(x=tics["file_name"], y=tics["tic"])])
    tic_fig.update_yaxes(title_text="TIC intensity")
    tic_fig.update_xaxes(showticklabels=False, title_text="Sample sequence")
    tic_fig.update_layout(margin={'t':0,'l':0,'b':0,'r':0})
    return tic_fig

@ui.refreshable
def get_posCtrls_inner(matches, select):
    matches = matches[matches["pcTargetID"] == select.value]
    posCtrl_fig = go.Figure(go.Bar(x=matches["file_name"], y=matches["intensity"]))
    posCtrl_fig.update_yaxes(title_text="Signal intensity")
    posCtrl_fig.update_xaxes(showticklabels=False, title_text="Positive control sequence")
    posCtrl_fig.update_layout(margin={'t':0,'l':0,'b':0,'r':0})
    return ui.plotly(posCtrl_fig).classes('w-full h-80')

def get_posCtrls_outer(id, mode):
    matches = pd.read_sql(f"SELECT * FROM posCtrlMatches JOIN posCtrlTargets ON posCtrlMatches.pcTargetID = posCtrlTargets.id JOIN sampleQC ON posCtrlMatches.sampleID = sampleQC.id WHERE experimentID = '{id}' AND sampleQC.analytical_mode='{mode}'",con)
    match_dict = matches.set_index('pcTargetID')['chemical_name'].to_dict()
    default_value = next(iter(match_dict))
    with ui.row().classes('w-full h-100'):
        posCtrl_select = ui.select(match_dict, label="Selected Positive Control", on_change=get_posCtrls_inner.refresh, value=default_value).classes('w-full h-15')
        get_posCtrls_inner(matches, posCtrl_select)

@ui.refreshable
def get_intStd_inner(matches, select):
    matches = matches[matches["isTargetID"] == select.value]
    intStd_bars = go.Figure(go.Bar(x=matches["file_name"], y=matches["intensity"]))
    intStd_bars.update_yaxes(title_text="Signal intensity")
    intStd_bars.update_xaxes(showticklabels=False, title_text="Sample sequence")
    intStd_bars.update_layout(margin={'t':0,'l':0,'b':0,'r':0})
    inner_panel = ui.grid(columns=2).classes('w-full h-100')
    intStd_error_plot = go.Figure(go.Scatter(x=matches["mass_error"], y=matches["time_error"], text=matches["file_name"], mode='markers', marker=dict(color=matches.index, colorscale='Turbo', showscale=True, colorbar={"title":{"text":"Sample sequence", "side":"right"}})))
    intStd_error_plot.update_yaxes(title_text="Time error (s)")
    intStd_error_plot.update_xaxes(title_text="Mass error (ppm)")
    intStd_error_plot.update_layout(margin={'t':0,'l':0,'b':0,'r':0})
    with inner_panel:
        ui.plotly(intStd_bars).classes('w-full h-80')
        ui.plotly(intStd_error_plot).classes('w-full h-80')
    return inner_panel

def get_intStds_outer(id, mode):
    matches = pd.read_sql(f"SELECT * FROM intStdMatches JOIN intStdTargets ON intStdMatches.isTargetID = intStdTargets.id JOIN sampleQC ON intStdMatches.sampleID = sampleQC.id WHERE experimentID = '{id}' AND sampleQC.analytical_mode='{mode}'",con)
    match_dict = matches.set_index('isTargetID')['chemical_name'].to_dict()
    default_value = next(iter(match_dict))
    with ui.row().classes('w-full h-100'):
        intStd_select = ui.select(match_dict, label="Selected Internal Standard", on_change=get_intStd_inner.refresh, value=default_value).classes('w-1/2 h-15')
        get_intStd_inner(matches, intStd_select)

@ui.refreshable
def qc_dashboard():
    id = exp_select.value
    mode = mode_select.value
    if id == None or mode == None:
        ui.label("Select an experiment and analytical mode above to begin.")
    else:
        metadata = get_metadata(id, mode)
        with ui.card().classes("w-full"):
            ui.label("Metadata, Chromatograms & Scans").classes("w-full font-bold text-lg")
            with ui.row(align_items="baseline"):
                ui.label(f"QC results for {id}.")
                ui.label(f"Path: {metadata['path']}")
            with ui.row(align_items="baseline"):
                ui.label(f"Run date: {metadata['run_date']}")
                if metadata['eics'] == 'NA':
                    ui.label("No EICs available.")
                else:
                    ui.link("Internal standard extracted chromatograms", metadata["eics"][2:], new_tab=True)
            ui.label(f"Scans (Mean ± SEM): {get_scanstats(id, mode)}")
        experiment_figs = get_replicability(id, mode)
        with ui.card().classes("w-full"):
            ui.label("Feature & Triplicate Replicability").classes("w-full font-bold text-lg")
            with ui.row(wrap=True).classes("justify-around w-full"):
                ui.plotly(experiment_figs["cv"]).classes('max-w-110 grow h-80')
                ui.plotly(experiment_figs["featnum"]).classes('max-w-110 grow h-80')
                ui.plotly(experiment_figs["pairwise"]).classes('max-w-110 grow h-80')
        with ui.row(wrap=True).classes("w-full justify-between"):
            with ui.card().classes("w-100 grow"):
                ui.label("Total Ion Chromatogram").classes("w-full font-bold text-lg")
                ui.plotly(get_tics(id, mode)).classes('w-full h-100')
            with ui.card().classes("w-100 grow"):
                ui.label("Positive Controls").classes("w-full font-bold text-lg")
                get_posCtrls_outer(id, mode)
        with ui.card().classes("w-full"):
            ui.label("Internal Standards").classes("w-full font-bold text-lg")
            get_intStds_outer(id, mode)

@ui.refreshable
def make_exp_select():
    if isinstance(date, str):
        date_range = date
    else:
        date_range = date.value
    start_date, end_date = date_range.split(" - ")
    start_time = mktime(datetime.strptime(start_date, "%Y-%m-%d").timetuple())
    end_time = mktime(datetime.strptime(end_date, "%Y-%m-%d").timetuple()) + 86400
    experiments = pd.read_sql(f"SELECT * FROM experiment WHERE start_time BETWEEN {start_time} AND {end_time}", con)
    experiments["dirname"] = experiments["path"].str[20:]
    exp_dict = {}
    for i in experiments.index:
        exp_dict[experiments.loc[i, "id"]] = f"{experiments.loc[i, 'id']}: {experiments.loc[i, 'dirname']}"
    exp_select = ui.select(exp_dict, label="Selected Experiment", on_change=qc_dashboard.refresh).classes("w-150")
    return exp_select

##save state
with ui.row(align_items="baseline"):
    date = initial_range
    #must make exp_select a global var to access value in qc_dashboard
    exp_select = make_exp_select()
    mode_select = ui.radio({"hilicpos": "HILIC(+)", "c18neg": "C18(-)"}, on_change=qc_dashboard.refresh).props("inline")
    date = ui.date_input('Range', value=initial_range, range_input=True, on_change=make_exp_select.refresh).classes("w-60")

qc_dashboard()

ui.run(port=8090)