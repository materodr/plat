"""A program that takes the place of MATLAB in the tests.

It follows the exchange of files of src/model/matlab_server_code.py. The
name of the manager file tells what it answers.
"""

import os
import shlex
import sys

from tests.support import SOURCE_FOLDER_STR

PROGRAM_STR = r'''
import json, os, re, sys, time
sys.path.insert(0, SOURCE_FOLDER)
from model.mat_cells import cell_rows, mat_file_bytes, read_mat_file
folder = re.search(r"addpath\('(.*?)'\);", sys.argv[2]).group(1)
folder = folder.replace("''", "'")
if os.path.exists(os.path.join(os.path.dirname(sys.argv[0]), "broken")):
    print("License checkout failed.")
    sys.exit(1)
def versions(manager):
    # A test writes the versions that a manager has now.
    path = os.path.join(os.path.dirname(manager), "versions.json")
    if os.path.exists(path):
        with open(path) as version_file:
            return json.load(version_file)
    return [["analysis model manager", os.path.basename(manager)],
            ["analysis model", "sample.slx"], ["analysis model link", ""]]


open(os.path.join(folder, "ready"), "w").close()
request = os.path.join(folder, "request.json")
while os.path.isdir(folder):
    if os.path.exists(request):
        with open(request) as request_file:
            content = json.load(request_file)
        os.unlink(request)
        name = os.path.basename(content["manager"])
        if name == "closes.m":
            sys.exit(1)
        answer = {"id": content["id"], "problem": "", "types": [
            "broken loop", "command"], "names": ["BL", "cmd"]}
        if name == "lacks.m":
            answer["problem"] = "It has no method get_siso_models."
        if name == "type.m":
            answer["types"] = ["loop", "command"]
        if name == "twice.m":
            answer["names"] = ["BL", "BL"]
        if name == "slow.m" and "models" in content:
            time.sleep(60)
        if name == "fails.m":
            answer["problem"] = "Its method get_siso_models failed: no."
        elif "reads_information" in content:
            rows = [] if name == "plain.m" else versions(content["manager"])
            answer["names"] = [row[0] for row in rows]
            answer["values"] = [row[1] for row in rows]
        elif "models" in content:
            names = [os.path.basename(path) for path in content["models"]]
            rows = [["model"] + content["siso_names"]] + [
                [model] + [1.0] * len(content["siso_names"])
                for model in names]
            pieces = content["information"]
            with open(os.path.join(folder, "matrix.mat"), "wb") as matrix:
                matrix.write(mat_file_bytes({
                    "information": [list(pair) for pair in zip(
                        pieces[::2], pieces[1::2])],
                    "manager_information": versions(content["manager"]),
                    "subindex": cell_rows(read_mat_file(os.path.join(
                        folder, "subindex.mat"))["subindex"]),
                    "siso_matrix": rows,
                    # 2 / (s + 1), as {A, B, C, D}.
                    "a_b_c_d_matrix": [rows[0]] + [
                        [row[0]] + [[[-1.0, 1.0, 2.0, 0.0]]] * (len(row) - 1)
                        for row in rows[1:]],
                    "siso_types": [
                        [siso, "broken loop" if siso == "BL" else "command"]
                        for siso in content["siso_names"]]}))
        part = os.path.join(folder, "answer.part")
        with open(part, "w") as answer_file:
            json.dump(answer, answer_file)
        os.replace(part, os.path.join(folder, "answer.json"))
    time.sleep(0.01)
'''


def write_matlab(root_str: str, release_str: str = "R2026b") -> str:
    """Write an installed MATLAB that only answers the app.

    Inputs:
        root_str: the folder of the installation, created here.
        release_str: its version.
    Outputs: the path of its program.
    """
    folder_str = os.path.join(root_str, "bin")
    os.makedirs(folder_str)
    with open(os.path.join(root_str, "VersionInfo.xml"), "w",
              encoding="utf-8") as version_file:
        version_file.write(f"<release>{release_str}</release>")
    code_str = os.path.join(folder_str, "server.py")
    with open(code_str, "w", encoding="utf-8") as code_file:
        code_file.write(PROGRAM_STR.replace("SOURCE_FOLDER",
                                            repr(SOURCE_FOLDER_STR)))
    name_str = "matlab.exe" if sys.platform == "win32" else "matlab"
    path_str = os.path.join(folder_str, name_str)
    with open(path_str, "w", encoding="utf-8") as program_file:
        program_file.write(
            "#!/bin/sh\nexec "
            f'{shlex.join([sys.executable, code_str])} "$@"\n')
    os.chmod(path_str, 0o755)
    return path_str
