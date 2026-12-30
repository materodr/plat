"""The folders that Git and SVN control (LLFR-00785).

This module is pure Python and has no user interface code (COR-00009).
"""

import os
import re
import subprocess

from model.plant_models import find_plant_models, is_plant_model

# LLFR-00790: the linear models of a folder, in its subfolders too.
MODEL_PATTERN_STR = ":(glob,icase)**/plm*.mat"
GIT_TUPLE = ("git", "--no-pager", "--no-optional-locks",
             "-c", "core.fsmonitor=false")
# An app that the user opens doesn't have the folders of the terminal.
PROGRAM_FOLDER_TUPLE = ("/opt/homebrew/bin", "/usr/local/bin")
ANSWER_LIMIT_S = 20.0


def working_copy_folder(path_str: str) -> str:
    """Find the folder in which the version control of a file starts.

    Inputs:
        path_str: the path of the file, or of a folder.
    Outputs: the path of the folder, or "" when the file is in neither
        Git nor SVN here (LLFR-00785).
    """
    svn_folder_str = ""
    folder_str = (path_str if os.path.isdir(path_str)
                  else os.path.dirname(path_str))
    while True:
        # In a worktree of Git, ".git" is a file.
        if not svn_folder_str and os.path.exists(
                os.path.join(folder_str, ".git")):
            return folder_str
        # Old versions of SVN have ".svn" in every folder.
        if os.path.isdir(os.path.join(folder_str, ".svn")):
            svn_folder_str = folder_str
        elif svn_folder_str:
            return svn_folder_str
        parent_str = os.path.dirname(folder_str)
        if parent_str == folder_str:
            return svn_folder_str
        folder_str = parent_str


def path_in_working_copy(path_str: str) -> str:
    """Write a path from the folder of its version control (LLFR-00785).

    Inputs:
        path_str: the path of the file.
    Outputs: a path such as "plat/models/a.m", which starts with the name
        of that folder, or the full path of a file without one.
    """
    folder_str = working_copy_folder(path_str)
    name_str = os.path.basename(folder_str)
    if not name_str:
        return path_str
    return os.path.normpath(os.path.join(
        name_str, os.path.relpath(path_str, folder_str)))


def file_version(path_str: str) -> tuple:
    """Read the version of a file or of a model folder (LLFR-00790).

    Inputs:
        path_str: the path. The version of a folder is that of its linear
            models.
    Outputs: a tuple (version control, link, revision) as the managers of
        the repository give it (LLFR-00503): "Git", "SVN" or "none", and a
        revision that ends with "(modified)" when something isn't
        committed. It is () when the version can't be known.
    """
    if not os.path.exists(path_str):
        return ()
    copy_str = working_copy_folder(path_str)
    if not copy_str:
        # Without a working copy, no program has to be started.
        return ("none", "", "")
    read = (git_version if os.path.exists(os.path.join(copy_str, ".git"))
            else svn_version)
    try:
        version_tuple = read(path_str)
    except (OSError, subprocess.SubprocessError):
        return ()
    if not version_tuple:
        return ("none", "", "")
    control_str, link_str, revision_str, is_modified_b = version_tuple
    if is_modified_b:
        revision_str = f"{revision_str} (modified)".strip()
    # A link may hold a user name and a password.
    return (control_str, re.sub(r"^(\w+://)[^/]*@", r"\1", link_str),
            revision_str)


def ask(folder_str: str, *argument_tuple) -> str:
    """Run a command of Git or SVN (LLFR-00790).

    Inputs:
        folder_str: the folder in which it runs.
        argument_tuple: the command.
    Outputs: its answer. Raises OSError without the program and
        SubprocessError when the command fails or takes too long.
    """
    option_dict = {}
    if os.name == "nt":
        option_dict = {"creationflags": subprocess.CREATE_NO_WINDOW}
    environment_dict = dict(os.environ)
    environment_dict["PATH"] = os.pathsep.join(
        [environment_dict.get("PATH", ""), *PROGRAM_FOLDER_TUPLE])
    return subprocess.run(
        argument_tuple, cwd=folder_str, env=environment_dict, check=True,
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, timeout=ANSWER_LIMIT_S,
        **option_dict).stdout.decode("utf-8", "replace").strip("\r\n")


def git_version(path_str: str) -> tuple:
    """Read a version from Git (LLFR-00790).

    Inputs:
        path_str: the path of a file or of a model folder.
    Outputs: a tuple ("Git", link, revision, whether it is modified), or ()
        when Git doesn't have it. Raises as ask.
    """
    is_folder_b = os.path.isdir(path_str)
    folder_str = path_str if is_folder_b else os.path.dirname(path_str)
    name_str = (MODEL_PATTERN_STR if is_folder_b
                else f":(literal){os.path.basename(path_str)}")

    def answer(*argument_tuple) -> str:
        """Ask Git about the path (LLFR-00790).

        Inputs:
            argument_tuple: the command of Git.
        Outputs: its answer. Raises as ask.
        """
        return ask(folder_str, *GIT_TUPLE, *argument_tuple)

    if not answer("ls-files", "--", name_str):
        return ()
    try:
        link_str = answer("remote", "get-url", "origin")
    except subprocess.CalledProcessError:
        # A repository of this computer only.
        link_str = ""
    # The linear models that Git ignores aren't in the revision either.
    return ("Git", link_str,
            answer("log", "-1", "--format=%H", "--", name_str),
            bool(answer("status", "--porcelain", "--", name_str)
                 or answer("ls-files", "--others", "--", name_str)))


def svn_version(path_str: str) -> tuple:
    """Read a version from SVN (LLFR-00790).

    Inputs:
        path_str: the path of a file or of a model folder.
    Outputs: a tuple ("SVN", link, revision, whether it is modified), or ()
        when SVN doesn't have it. Raises as ask.
    """
    is_folder_b = os.path.isdir(path_str)
    folder_str = path_str if is_folder_b else os.path.dirname(path_str)
    # The last "@" tells SVN that the others are part of the name.
    name_str = "." if is_folder_b else f"{os.path.basename(path_str)}@"
    ask(folder_str, "svn", "--version", "--quiet")
    try:
        link_str = ask(folder_str, "svn", "info", "--show-item", "url",
                       name_str)
    except subprocess.CalledProcessError:
        return ()
    revision_str = ask(folder_str, "svn", "info", "--show-item",
                       "last-changed-revision", name_str)
    # The first two columns say what changed. The others are for example
    # those of a locked file, and a changelist has a line for its name.
    line_list = [
        line_str for line_str in ask(
            folder_str, "svn", "status", "--no-ignore",
            name_str).splitlines()
        if line_str[:2].strip() and not line_str.startswith("---")]
    if is_folder_b:
        # The name comes after 8 columns with the state.
        line_list = [
            line_str for line_str in line_list
            if is_plant_model(line_str[8:]) or line_str[0] in "?I"
            and find_plant_models(os.path.join(folder_str, line_str[8:]))]
    return "SVN", link_str, revision_str, bool(line_list)
