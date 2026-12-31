# Low-Level Functional Requirements

Prefix: `LLFR`. Prefixes and files: see [README.md](README.md).
Rules for creating and changing functional requirements: LLPR-00047, LLPR-00012, LLPR-00048 in [low_level_process_requirements.md](low_level_process_requirements.md).
Each requirement names its parent in [high_level_functional_requirements.md](high_level_functional_requirements.md).

## Layout

### LLFR-00001 Top panel position
The top panel must span the full width of the main window, above the other panels.

*Parent: HLFR-00001*

### LLFR-00002 Side panels
The filtering panel, the analysis panel, the execute panel and the documentation panel must fill the space below the top panel side by side, from left to right.

*Parent: HLFR-00001*

### LLFR-00170 Width of the side panels at the start
The filtering panel, the analysis panel, the execute panel and the documentation panel must start with 20%, 28%, 34% and 18% of the width that they share.

*Parent: HLFR-00001*

### LLFR-00171 Line between the side panels
While the mouse is over a border between two side panels or drags it, the app must show a vertical blue line along that border.

*Parent: HLFR-00001*

### LLFR-00190 No focused button at the start
The main window, the index creation window, the envelope filter window, the summary table definition window and the custom analysis and criteria definition window must open without the keyboard focus on any of their buttons.

Note: The button with the focus has a blue border, which shows the last button that the user clicked or reached with the Tab key.

*Parent: HLFR-00001, HLFR-00007, HLFR-00019, HLFR-00158, HLFR-00169*

### LLFR-00003 Title of the analysis panel
The analysis panel must show its title at its top.

*Parent: HLFR-00001*

### LLFR-00004 Session buttons
The first group of the top panel must hold the buttons "New session", "Save session" and "Open saved session", in this order.

*Parent: HLFR-00002*

### LLFR-00005 Creation buttons
The second group of the top panel must hold the buttons "Index", "Envelope filter", "Summary table definition" and "Custom analysis and criteria", in this order.

*Parent: HLFR-00002*

### LLFR-00239 Buttons of the third group
The third group of the top panel must hold the buttons "Play", "Pause", "Cancel" and "MATLAB", in this order.

*Parent: HLFR-00002*

### LLFR-00240 Icon of the MATLAB button
The icon of the "MATLAB" button must be a window with a command prompt.

*Parent: HLFR-00002*

### LLFR-00138 Icons of the top panel
Each button of the top panel must show an icon in place of its name.

*Parent: HLFR-00002*

### LLFR-00188 Pencil of the creation buttons
The icons of the "Index", "Envelope filter", "Summary table definition" and "Custom analysis and criteria" buttons of the top panel must be a list, a funnel, the columns of a table and an arrow over a curve, each with a pencil in its bottom right corner that is blue while the button is enabled.

Note: The pencil means to create or edit a file. The buttons that load a file have the icons without it (LLFR-00176, LLFR-00178, LLFR-00438, LLFR-00566).

*Parent: HLFR-00002*

### LLFR-00595 Pencil of the custom analysis
The pencil of the "Custom analysis and criteria" button must be farther to the right than those of the other buttons, so that the whole curve is seen.

*Parent: HLFR-00002*

### LLFR-00189 Size of the top panel buttons
Each button of the top panel must have sides 6 pixels longer, and an icon 4 pixels larger, than those of the icon buttons of the filtering panel, except as in LLFR-00758.

*Parent: HLFR-00002*

### LLFR-00139 Names of the top panel buttons
While the mouse is over a button of the top panel, the app must show a tip with the name of the button and what it does.

*Parent: HLFR-00002*

### LLFR-00140 Joined buttons
The buttons of each group of the top panel must touch each other, with a gap between the groups.

*Parent: HLFR-00002*

### LLFR-00254 Same corners everywhere
The panels, lists, tables and buttons of every window of the app must have corners of the same radius, except where two joined buttons touch (LLFR-00140).

*Parent: HLFR-00001, HLFR-00002, HLFR-00007, HLFR-00019*

### LLFR-00141 Active button
A button of the top panel must have a dark background while its function runs or its window is open.

*Parent: HLFR-00002*

### LLFR-00716 Look of the author and the version
The top panel must show the name "Mateus Rodrigues" underlined and the version as the letter `v` followed by the number of COR-00022.

*Parent: HLFR-00225*

### LLFR-00717 Author in a narrow window
When the top panel is too narrow for its buttons and the text of the author, the app must hide the author and the version.

*Parent: HLFR-00225*

### LLFR-00718 Information button
The fourth group of the top panel must hold the button "Information", with the icon of a letter i in a circle.

*Parent: HLFR-00002, HLFR-00226*

### LLFR-00719 Parts of the information window
The information window must show, from top to bottom, the parts "Author", "Terms of use" and "Command line".

*Parent: HLFR-00226*

### LLFR-00720 Contact of the author
The part "Author" must show the e-mail address `materodr@outlook.com` as a link that opens a new message in the mail program of the system.

*Parent: HLFR-00226*

### LLFR-00721 Text of the terms of use
The part "Terms of use" must show the text "© 2026 Mateus Rodrigues. plat is free to use and to share. You may copy and redistribute it, unchanged and with this notice, at no charge. You may not sell it, alone or as part of any product, package or paid service."

*Parent: HLFR-00226*

### LLFR-00722 Text of the command line
The part "Command line" must say that the use of plat from the command line will come in a later version.

*Parent: HLFR-00226*

### LLFR-00723 Mail program that can't be opened
When the mail program can't be opened, the app must say so in a message with the e-mail address.

*Parent: HLFR-00226, HLFR-00067*

### LLFR-00724 Texts that can be copied
The information window must let the user select and copy its texts.

*Parent: HLFR-00226*

### LLFR-00773 Place of the title
The app must leave the place of the title of the main window to the operating system.

Note: macOS 26 puts the titles of the windows to the right of the window buttons, and Windows puts them at the left end. The system also cuts a title that is too long at its end.

*Parent: HLFR-00249*

### LLFR-00774 Name of the session
The name of the session must be that of its file without the extension `.plat`.

*Parent: HLFR-00250*

### LLFR-00775 Title of a session without a file
While the session has no file, the title of the main window must be "Plat".

Note: For example, after a click on "New session".

*Parent: HLFR-00249, HLFR-00250*

### LLFR-00776 Title updated
Each time a session is saved, opened, reopened or replaced by a new one, the app must update the title of the main window.

Note: Unsaved changes leave the title as it is.

*Parent: HLFR-00250*

## MATLAB

### LLFR-00241 Files accepted as MATLAB
The app must accept as the executable file of MATLAB the MATLAB app on macOS, `matlab.exe` on Windows and `matlab` on Linux.

Note: For example, `/Applications/MATLAB_R2026b.app`.

*Parent: HLFR-00090*

### LLFR-00242 File that isn't MATLAB
When the file that the user chooses as MATLAB isn't one of an installed MATLAB (LLFR-00241), the app must refuse it with a message that says why.

*Parent: HLFR-00090, HLFR-00067*

### LLFR-00243 Tip of the MATLAB button
The tip of the "MATLAB" button must show the version and the path of the chosen MATLAB or, without one, a text that says that none is chosen.

*Parent: HLFR-00090*

### LLFR-00303 Green MATLAB button
While a MATLAB is linked, the "MATLAB" button must have a light green background.

Note: A MATLAB is linked when it is chosen, still exists and didn't fail the last time that the app started it. While the function of the button runs, LLFR-00141 applies.

*Parent: HLFR-00090*

### LLFR-00244 Change of MATLAB
When the user chooses another MATLAB, the app must close the one that it started before.

*Parent: HLFR-00090*

### LLFR-00245 Managers read after the choice of MATLAB
When the user chooses a MATLAB, the app must read with it the analysis model manager and the managers of the analysis set.

*Parent: HLFR-00090, HLFR-00078, HLFR-00084*

### LLFR-00248 MATLAB that no longer exists
When the chosen MATLAB no longer exists, the app must work as if none were chosen.

*Parent: HLFR-00091*

### LLFR-00249 MATLAB kept by the sessions
The app must keep the chosen MATLAB when the user starts a new session or opens a session.

*Parent: HLFR-00090*

## Session

### LLFR-00006 New session clears the choices
When the user clicks "New session", the app must clear every choice of the filtering panel and the filter set.

*Parent: HLFR-00003*

### LLFR-00007 Session file contents
The session file must hold the path of the model folder, the path of the index file, the path of the envelope filter file, the ticks of the configurations and the elements of the filter set.

*Parent: HLFR-00004*

### LLFR-00008 Session restored
When the user opens a session file, the app must replace the current choices and the filter set with those of the file.

*Parent: HLFR-00005*

### LLFR-00009 Moved files
When a path held in an opened session file or filter set file doesn't exist, the app must ask the user where the file or folder is.

*Parent: HLFR-00005, HLFR-00066*

### LLFR-00010 Missing file not found
When the user doesn't say where a missing file or folder is (LLFR-00009), the app must keep the current choices, the filter set and the analysis set as they were before the opening.

*Parent: HLFR-00005, HLFR-00066*

### LLFR-00011 Unsaved session
When the current choices or the filter set differ from those of the last saved or opened session, or from the empty initial state when there is none, the app must ask for confirmation before it starts a new session or opens a session.

*Parent: HLFR-00006*

### LLFR-00518 Contents of the automatic save
The automatic save must hold the current session, the path of its session file and the session as it was last saved or opened.

*Parent: HLFR-00166*

### LLFR-00519 Place of the automatic save
The app must keep the automatic save in a file of its own, in the folder that the operating system gives for the data of the app.

Note: The session files of the user only change with the save button.

*Parent: HLFR-00166*

### LLFR-00520 Automatic save that can't be written
When the automatic save can't be written, the app must ask about the unsaved changes, as in LLFR-00011, before it closes.

*Parent: HLFR-00166, HLFR-00006*

### LLFR-00521 No session to reopen
When there is no last session or the last session was empty, the app must open in its empty initial state.

*Parent: HLFR-00167*

### LLFR-00522 Reopened session
When the app reopens the last session, it must restore it as an opened session file (LLFR-00008), with the path of its session file and its unsaved changes.

Note: The cases wait for the execution, as in LLFR-00271.

*Parent: HLFR-00167*

### LLFR-00523 DELETED
DELETED

### LLFR-00813 Missing file of the last session
When a file or folder of the last session doesn't exist, the app must open in its empty initial state, without a message.

Note: The session file itself is the exception (LLFR-00524). The owner decided this on 2026-12-30. The user can still open the session file, and the app then asks where the missing file is (LLFR-00009).

*Parent: HLFR-00167*

### LLFR-00524 Session file that no longer exists
When the session file of a reopened session no longer exists, the app must treat all its choices as unsaved.

*Parent: HLFR-00167, HLFR-00006*

### LLFR-00525 Last session that can't be read
When the last session can't be read, the app must say why in a message.

*Parent: HLFR-00167, HLFR-00067*

### LLFR-00532 Last session that couldn't be restored
When the last session can't be read or one of its files is missing (LLFR-00813), the app must keep it while the current session is empty.

Note: For example, a session whose files are on a disk that isn't connected. The app then tries it again at the next start.

*Parent: HLFR-00167*

### LLFR-00526 DELETED
DELETED

### LLFR-00758 Arrow of the open button
The open button of the top panel must have a small arrow to the right of its folder, which makes it 14 pixels wider.

Note: The two parts look like one button, as in pitangas_plot. A click on the folder opens the file dialog.

*Parent: HLFR-00244*

### LLFR-00759 Click on the arrow
A click on the arrow of the open button must show the list of recent sessions below the button.

*Parent: HLFR-00244*

### LLFR-00760 Active open button
While the list of recent sessions is open, the open button must have the dark background of LLFR-00141.

*Parent: HLFR-00244*

### LLFR-00761 Sessions remembered
When a session file is opened or saved, the app must put its path first among the 20 paths that it remembers.

Note: Each path is there once. A session that can't be opened doesn't count, and the last session that the app reopens does (HLFR-00167). There are 20, so that the list still shows 10 when some files are missing.

*Parent: HLFR-00244, HLFR-00245*

### LLFR-00762 Sessions shown
The list of recent sessions must show the first 10 remembered paths whose files exist when it opens.

Note: The others stay remembered, so a session comes back with its file, for example on a disk that is connected again.

*Parent: HLFR-00245, HLFR-00247*

### LLFR-00763 Place of the recent sessions
The app must keep the remembered paths in its settings, beside the last folders (LLFR-00148).

*Parent: HLFR-00246*

### LLFR-00764 Parts of the list of recent sessions
The list must show "Browse…", the recent sessions and "Clear recent sessions", in this order, with a line between them.

Note: "Browse…" does the same as a click on the folder. "Clear recent sessions" asks nothing and deletes no file.

*Parent: HLFR-00244, HLFR-00248*

### LLFR-00765 Line of a recent session
The line of a recent session must have the name of its file in bold and its folder in a paler color.

Note: The middle of a long folder is cut.

*Parent: HLFR-00244*

### LLFR-00772 Highlighted recent session
The list must highlight the recent session that is under the mouse or that the arrow keys reached.

*Parent: HLFR-00244*

### LLFR-00766 Path of a recent session
While the mouse is over a recent session, the app must show the path of its file in a tip.

*Parent: HLFR-00244*

### LLFR-00767 Recent session chosen
When the user chooses a recent session, the app must open it as one chosen in the file dialog.

Note: The unsaved changes are asked about first (LLFR-00011).

*Parent: HLFR-00244, HLFR-00006*

### LLFR-00768 No recent sessions
When there is no session to show, the list must show the text "No recent sessions" in their place.

*Parent: HLFR-00244, HLFR-00247*

### LLFR-00769 Highlight of the open button
While the mouse is over one part of the open button, the app must highlight only that part.

*Parent: HLFR-00244*

### LLFR-00012 Unsaved filter set
When the filter set has changes that are saved neither in a filter set file nor in a session file, the app must ask for confirmation before it opens a filter set file.

*Parent: HLFR-00006, HLFR-00066*

### LLFR-00013 Unsaved envelope filter
When the envelope filter has changes that aren't saved, the envelope filter window must ask for confirmation before it starts a new filter, opens a filter or closes.

*Parent: HLFR-00006*

## Index creation

### LLFR-00014 Index creation window
When the user clicks "Index", the app must open a window with the title "Index creation".

*Parent: HLFR-00007*

### LLFR-00015 Seed model button
The index creation window must have a button that opens a file dialog in which the user chooses one seed model.

*Parent: HLFR-00008*

### LLFR-00016 Folder button of the index
The index creation window must have a button that opens a dialog in which the user chooses the folder of the models to index.

*Parent: HLFR-00008*

### LLFR-00017 Files button of the index
The index creation window must have a button that opens a file dialog in which the user can select several models of one folder.

Note: The dialog is that of the operating system, with Ctrl (Cmd on macOS) and Shift for several files.

*Parent: HLFR-00008*

### LLFR-00018 New selection replaces the earlier one
When the user chooses a folder or a group of files, the index creation window must use it in place of the earlier folder or group.

*Parent: HLFR-00008*

### LLFR-00019 Plant linear model files
The app must count as a plant linear model only a `.mat` file whose name starts with `plm`, in uppercase or lowercase letters.

*Parent: HLFR-00008, HLFR-00013, HLFR-00047*

### LLFR-00020 Refused selection
When the user selects as the seed model or as a model to index a file that isn't a plant linear model (LLFR-00019), the index creation window must refuse the file with a message that says why.

*Parent: HLFR-00008, HLFR-00067*

### LLFR-00021 Seed model in the index
The index must hold the seed model only when it is one of the models to index.

*Parent: HLFR-00008*

### LLFR-00022 Start button hidden
The index creation window must hide the start button while the seed model or the models to index aren't chosen.

*Parent: HLFR-00009*

### LLFR-00023 Index file chosen at the start
When the user clicks the start button, the app must ask for the folder and the name of the index file before it reads the models.

*Parent: HLFR-00009, HLFR-00017*

### LLFR-00024 Progress numbers
The progress window must show the number of models already processed and the total number of models to index.

*Parent: HLFR-00010*

### LLFR-00025 Cancelled index
When the user cancels the index creation, the app must stop it without writing an index file.

*Parent: HLFR-00011*

### LLFR-00026 Seed model without y_trim
When the chosen seed model has no `y_trim` cell matrix with two columns, the index creation window must refuse it with a message that says why.

*Parent: HLFR-00012, HLFR-00067*

### LLFR-00027 Values from the second column
The index creation must take the value of a variable from the second column of `y_trim`, in the row whose first column holds the name of the variable.

*Parent: HLFR-00013*

### LLFR-00028 Subfolders of any depth
When the user chooses a folder, the app must look for plant linear models in the folder and in its subfolders of every depth.

*Parent: HLFR-00013, HLFR-00047*

### LLFR-00029 Values without rounding
The index must hold each value as it is stored in the model, without rounding.

*Parent: HLFR-00013*

### LLFR-00030 Model without a variable
When a model lacks one or more variables of the seed model, the index creation must skip it.

*Parent: HLFR-00014*

### LLFR-00031 Model with a value that isn't a number
When a model has, for a variable of the seed model, a value that isn't a number, such as a text, `NaN`, `Inf` or `-Inf`, the index creation must skip it.

*Parent: HLFR-00014*

### LLFR-00032 Unreadable model
When a model can't be read or has no `y_trim`, the index creation must skip it.

*Parent: HLFR-00014*

### LLFR-00033 No model left for the index
When no model can enter the index, the app must show the warning list without writing an index file.

*Parent: HLFR-00014, HLFR-00018*

### LLFR-00151 Index window kept open
When the user closes the result of an index creation, the app must keep the index creation window open.

*Parent: HLFR-00007, HLFR-00209*

### LLFR-00034 First of the repeated names
When several plant linear models share a file name, the index creation and the comparison of the index with the folder must use the first one in the alphabetical order of their paths relative to the chosen folder.

*Parent: HLFR-00015, HLFR-00049*

### LLFR-00035 Name of the index matrix
The cell matrix of the index file that holds the values of the models must have the name `index`.

*Parent: HLFR-00016*

### LLFR-00036 First cell of the index
The cell in the first row and first column of the index must hold the text `model`.

*Parent: HLFR-00016*

### LLFR-00154 Ranges of the index
The index file must also hold a cell matrix named `ranges`, with the texts `variable`, `minimum` and `maximum` in its first row and, in each other row, a variable with its minimum and its maximum.

*Parent: HLFR-00070*

### LLFR-00185 Index file without its ranges
When the `ranges` matrix of an index file is missing or isn't as in LLFR-00154, the app must take the minimum and the maximum of each variable from the values of the models in that file.

Note: For example, an index file made before this matrix was added.

*Parent: HLFR-00070*

### LLFR-00037 Prefix of the index file
When the name that the user chooses for an index file doesn't start with `Index_`, the app must add `Index_` before it.

*Parent: HLFR-00017*

### LLFR-00038 Replacing an index file
When the name of an index file, with its prefix (LLFR-00037), is that of an existing file, the app must ask for confirmation before it replaces the file.

*Parent: HLFR-00017*

### LLFR-00039 Reasons of the warning list
The warning list must give as the reason of a skipped model one of these: repeated file name, missing variables, value that isn't a number, no `y_trim`, or file that can't be read.

*Parent: HLFR-00018*

### LLFR-00040 Missing variables named
The warning list must name the variables that a skipped model lacks.

*Parent: HLFR-00018*

## Envelope filter creation

### LLFR-00041 Envelope filter window
When the user clicks "Envelope filter", the app must open a window with the title "Envelope filter".

*Parent: HLFR-00019*

### LLFR-00042 New filter empties the window
When the user starts a new envelope filter, the window must empty both variable lists, the configuration menu and the limits table.

*Parent: HLFR-00020*

### LLFR-00043 Open button of the filter
The envelope filter window must have a button that opens a file dialog in which the user chooses a saved envelope filter file.

*Parent: HLFR-00021*

### LLFR-00145 File buttons of the filter
The envelope filter window must show its new, save and open buttons with the icons and the style of those of the top panel.

*Parent: HLFR-00020, HLFR-00021, HLFR-00039*

### LLFR-00044 Configurations of an opened filter
The envelope filter window must read the configuration variables, their breakpoints and the configurations of an opened filter from its `configurations` matrix (LLFR-00090).

*Parent: HLFR-00022*

### LLFR-00045 Opened filter without an index
The envelope filter window must let the user edit the breakpoints and the limits of an opened filter while no index file is chosen.

*Parent: HLFR-00023*

### LLFR-00046 Available variables
The envelope filter window must list, as available variables, the variables of the chosen index that are in neither the configuration list nor the flight envelope list.

*Parent: HLFR-00024*

### LLFR-00178 Icon of the index choice
The button of the envelope filter window that chooses the index must show only the icon of a list, with its name in a tip.

*Parent: HLFR-00024*

### LLFR-00142 Search of the variables
The envelope filter window must have, directly below the available variables, a search box that filters them as LLFR-00104 to LLFR-00114 say for the models.

*Parent: HLFR-00024*

### LLFR-00047 Another index
When the user chooses another index file, the window must keep the variable lists, the breakpoints and the limits of the envelope filter, except as in LLFR-00048.

*Parent: HLFR-00024*

### LLFR-00048 Index without a variable of the filter
When the chosen index lacks a variable of the envelope filter, the window must ask the user whether to refuse the index or to remove the variable from the filter.

*Parent: HLFR-00024, HLFR-00067*

### LLFR-00049 One list for each variable
The envelope filter window must keep each variable in at most one of the configuration list and the flight envelope list.

*Parent: HLFR-00025, HLFR-00028*

### LLFR-00050 Variables needed to save
The app must save an envelope filter only when each of its two variable lists has at least one variable.

*Parent: HLFR-00025, HLFR-00028, HLFR-00039*

### LLFR-00051 Typed breakpoints
The window must show for each configuration variable a list of breakpoints to which the user can add numbers and from which the user can remove them.

*Parent: HLFR-00026*

### LLFR-00144 Icons to add, remove and autofill
Every button that adds, removes or autofills must show the icon of its function.

*Parent: HLFR-00025, HLFR-00026, HLFR-00027, HLFR-00028, HLFR-00063, HLFR-00068, HLFR-00083, HLFR-00086*

### LLFR-00052 Breakpoint that isn't a number
When the user types a breakpoint that isn't a finite number, the window must refuse it with a message that says why.

*Parent: HLFR-00026, HLFR-00067*

### LLFR-00053 Rounded breakpoints
The window must round each breakpoint to three decimals when the user adds it.

*Parent: HLFR-00037*

### LLFR-00054 Repeated breakpoint
The list of breakpoints of a variable must hold each value only once.

*Parent: HLFR-00026*

### LLFR-00055 Added breakpoint
When a breakpoint is added, the window must keep the limits of the configurations that already exist.

*Parent: HLFR-00026, HLFR-00029*

### LLFR-00056 Removed breakpoint
When the user removes a breakpoint, the window must ask for confirmation before it deletes the configurations that have it.

*Parent: HLFR-00026, HLFR-00006*

### LLFR-00057 Variable without breakpoints
While a configuration variable has no breakpoint, the configuration menu must be empty.

*Parent: HLFR-00026, HLFR-00030*

### LLFR-00058 Breakpoints needed to save
The app must save an envelope filter only when each of its configuration variables has at least one breakpoint.

*Parent: HLFR-00026, HLFR-00039*

### LLFR-00059 Autofill values
The autofill must use the distinct values that the variable has in the index after rounding to three decimals.

*Parent: HLFR-00027, HLFR-00037*

### LLFR-00060 Autofill over typed breakpoints
When a configuration variable already has breakpoints, the window must ask for confirmation before the autofill replaces them.

*Parent: HLFR-00027*

### LLFR-00061 Limits after the autofill
When the autofill replaces breakpoints, the window must keep the limits of the configurations whose values are all still breakpoints.

*Parent: HLFR-00027, HLFR-00029*

### LLFR-00062 Autofill without an index
The window must enable the autofill only while an index file is chosen.

*Parent: HLFR-00027*

### LLFR-00063 Combinations without models
The configuration menu must include the combinations that no model of the index has.

*Parent: HLFR-00029*

### LLFR-00136 Too many configurations
The envelope filter window must refuse, with a message that gives their number, breakpoints that would form more than 2,000 configurations.

Note: For example, the autofill of a variable that has a different value in each model.

*Parent: HLFR-00026, HLFR-00027*

### LLFR-00064 Added flight envelope variable
When the user adds a flight envelope variable, the window must add an empty row for it to the limits table of every configuration.

*Parent: HLFR-00028, HLFR-00031*

### LLFR-00065 Removed flight envelope variable
When the user removes a flight envelope variable, the window must delete only the row of that variable from the limits table of every configuration.

*Parent: HLFR-00028, HLFR-00031*

### LLFR-00153 Variables dragged between lists
When the user drops variables that were dragged from another list of the envelope filter window, the window must move them to the list on which they were dropped.

Note: The three lists are those of the available, the configuration and the flight envelope variables. LLFR-00071 and LLFR-00072 also apply to a drop.

*Parent: HLFR-00025, HLFR-00028*

### LLFR-00066 Menu texts
The configuration menu must show each configuration as the name and value of each configuration variable, separated by commas, in the order of the configuration variable list.

Note: For example, `flap 10, slat 20`.

*Parent: HLFR-00030*

### LLFR-00067 Limits table
The limits table must show, for the configuration chosen in the menu, one row for each flight envelope variable with its name, its "greater than or equal to" value and its "less than or equal to" value.

*Parent: HLFR-00031*

### LLFR-00152 Values of a variable in the index
While the mouse is over a row of the limits table, the window must show a tip with the minimum and the maximum of its variable in the chosen index (LLFR-00154, LLFR-00185), rounded to three decimals.

*Parent: HLFR-00031*

### LLFR-00174 No tip without an index
While no index file is chosen, the window must show no tip over the rows of the limits table.

*Parent: HLFR-00031*

### LLFR-00146 Space around the limit boxes
The limits table must leave an empty space between its header and its first text boxes.

*Parent: HLFR-00031*

### LLFR-00598 Height of the rows of the limits table
When the width of the limits table changes, the envelope filter window must fit the height of each of its rows to the name of its variable.

*Parent: HLFR-00031*

### LLFR-00155 Tab key in the limits table
When the user presses the Tab key in a text box of the limits table, the window must go to the text box at its right or, from the right one, to the left text box of the next row, except as in LLFR-00187.

*Parent: HLFR-00031*

### LLFR-00187 Tab key in the last text box
When the user presses the Tab key in the right text box of the last row of the limits table, the window must go to the button that passes all the models (LLFR-00073).

*Parent: HLFR-00031*

### LLFR-00157 Header of the limits table
The header of the limits table must be in bold letters 1 pixel smaller than those of the panel titles of its window.

Note: The two lines and the grey background of the header make letters of the same size look larger.

*Parent: HLFR-00031*

### LLFR-00173 Alignment of the limits table
The limits table must align the left of each column title with the left of what the rows show in that column: the variable names, the text boxes or the tick boxes.

*Parent: HLFR-00031*

### LLFR-00175 Space before the tick boxes
The limits table must leave at least 16 pixels between the "less than or equal to" text boxes and the tick boxes.

*Parent: HLFR-00031*

### LLFR-00158 Variable names in the limits table
The limits table must show the names of its variables in bold.

*Parent: HLFR-00031*

### LLFR-00068 Infinite limits typed
The limits table must accept `Inf` and `-Inf` typed in uppercase or lowercase letters.

*Parent: HLFR-00031*

### LLFR-00069 Invalid limit
When the user leaves a limit box whose text isn't a number, `Inf` or `-Inf`, the window must show a message that the value isn't valid.

*Parent: HLFR-00031*

### LLFR-00070 Invalid limit removed
When the user leaves a limit box with a value that isn't valid (LLFR-00069), the window must empty the box.

*Parent: HLFR-00031, HLFR-00040*

### LLFR-00071 Confirmed change of configuration variables
When the user confirms a change of the configuration variables, the window must form the configurations again with empty limits.

*Parent: HLFR-00032*

### LLFR-00072 Cancelled change of configuration variables
When the user doesn't confirm a change of the configuration variables, the window must keep the lists and the limits as they were.

*Parent: HLFR-00032*

### LLFR-00073 Pass all button
When the user chooses to pass all the models of a configuration, the window must fill every row of its limits table with `-Inf` as the "greater than or equal to" value and `Inf` as the "less than or equal to" value.

*Parent: HLFR-00033*

### LLFR-00074 Block all button
When the user chooses to block all the models of a configuration, the window must fill every row of its limits table with `Inf` as the "greater than or equal to" value and `-Inf` as the "less than or equal to" value.

*Parent: HLFR-00034*

### LLFR-00075 Row skip option
When the user turns off the filter of a row of the limits table, the window must fill that row with `-Inf` as the "greater than or equal to" value and `Inf` as the "less than or equal to" value.

*Parent: HLFR-00035*

### LLFR-00076 Row filter turned on again
When the user turns the filter of a row on again, the window must empty the limits of that row.

*Parent: HLFR-00035*

### LLFR-00077 Copy source
When the user clicks "Copy limits from", the window must let the user choose the configuration whose limits replace those of the configuration shown.

*Parent: HLFR-00036*

### LLFR-00078 Rounding of a typed limit
When the user leaves a limit box that holds a number with more than three decimals, the window must replace it with the number rounded to three decimals.

*Parent: HLFR-00037*

### LLFR-00079 Rounding text
The envelope filter window must show, next to the limits table, a text that says that values are rounded to three decimals.

*Parent: HLFR-00038*

### LLFR-00080 Name proposed for an opened filter
When the user saves an opened envelope filter, the file dialog must propose the name of the opened file.

*Parent: HLFR-00039*

### LLFR-00081 Replacing a filter file
When the user saves an envelope filter with a name that, with its prefix (LLFR-00093), is that of an existing file, the app must ask for confirmation before it replaces the file.

*Parent: HLFR-00039*

### LLFR-00082 Message about empty limits
When the user tries to save an envelope filter with empty limits, the app must name in a message the configurations and the variables whose limits are empty.

*Parent: HLFR-00040*

### LLFR-00083 Message about the limit order
When the user tries to save an envelope filter with limits that fail HLFR-00041, the app must name in a message the configurations and the variables of those limits.

*Parent: HLFR-00041*

### LLFR-00084 Names of the configuration matrices
The name of the cell matrix of a configuration must be the name and value of each configuration variable, joined by underscores, in the order of the configuration variable list.

Note: For example, `flap10_slat20`.

*Parent: HLFR-00042*

### LLFR-00085 Numbers in the configuration names
The name of a configuration must write the decimal point as `p` in a positive value and as `n` in a negative value, with `n0` after a negative whole value.

Note: For example, 2.5 is `2p5`, -2.5 is `2n5` and -10 is `10n0`, as in the file names of the GTM linear models.

*Parent: HLFR-00042*

### LLFR-00086 Characters in the configuration names
The name of a configuration must leave out the spaces of the variable names and have an underscore in place of each other character that isn't a letter from A to Z, a digit or an underscore.

*Parent: HLFR-00042*

### LLFR-00087 First character of the configuration names
When the name of a configuration would start with a digit or an underscore, the app must put `x` before it.

Note: MATLAB accepts only a letter as the first character of the name of a variable.

*Parent: HLFR-00042*

### LLFR-00088 Equal configuration names
When two configurations would have the same name, the app must refuse to save the filter with a message that names the configuration variables.

*Parent: HLFR-00042, HLFR-00067*

### LLFR-00089 Configuration name too long
When the name of a configuration would have more than 63 characters, the app must refuse to save the filter with a message that asks for fewer configuration variables.

Note: 63 characters is the limit of MATLAB for the name of a variable.

*Parent: HLFR-00042*

### LLFR-00090 Configurations matrix
The envelope filter file must also hold a cell matrix named `configurations`, with the names of the configuration variables in its first row, the names of the configurations in its first column and the values in the other cells.

*Parent: HLFR-00042*

### LLFR-00091 First cell of the configurations matrix
The cell in the first row and first column of the `configurations` matrix must hold the text `configuration`.

*Parent: HLFR-00042*

### LLFR-00092 Row order of the envelope table
The rows of the cell matrix of a configuration must follow the order of the flight envelope variable list.

*Parent: HLFR-00043*

### LLFR-00093 Prefix of the envelope filter file
When the name that the user chooses for an envelope filter file doesn't start with `EnvFilter_`, the app must add `EnvFilter_` before it.

*Parent: HLFR-00044*

### LLFR-00511 Filter without a file
While its envelope filter has no file, the envelope filter window must show the text "New filter" in place of the name.

*Parent: HLFR-00157*

### LLFR-00504 Filter that is already open
When the envelope filter that the user clicks is already open in the envelope filter window, the app must bring that window to the front with its changes.

*Parent: HLFR-00156*

### LLFR-00505 Another filter in the window
When the user clicks an envelope filter while the envelope filter window has unsaved changes to another one, the app must ask for confirmation before it opens the filter.

*Parent: HLFR-00156, HLFR-00006*

### LLFR-00094 DELETED
DELETED

## Envelope images

### LLFR-00822 Titles of the envelope tabs
The tabs of the envelope filter window must have the titles "Filter creation" and "Envelope images", in this order.

*Parent: HLFR-00257*

### LLFR-00823 Cells of the images
A click on a cell of the envelope images, or the Enter key on it, must open the choice of its image, the choice of its variable or the preview.

Note: Each image has a cell for its name, one for its x variable and one for its y variable. The preview is the last cell of a line that has an image. An image or variable that is still missing shows the text "Choose…".

*Parent: HLFR-00258, HLFR-00259, HLFR-00260, HLFR-00261*

### LLFR-00851 Widths of the columns of the images
The envelope images tab must let the user change the width of each column by dragging the border of its title.

Note: The owner asked for this on 2026-12-30.

*Parent: HLFR-00260*

### LLFR-00855 Columns that always fit
When the width of a column of the envelope images or of their table changes, the app must change the widths of the other columns so that all of them together fill the table exactly.

Note: The columns at the right of the dragged border change first. They lose first the width that their texts don't need, and at least the title of each column stays whole. The owner asked for this on 2026-12-30.

*Parent: HLFR-00260*

### LLFR-00853 Lines between the titles of the images
The header of the envelope images must show a vertical line at each border between two columns.

Note: The line shows where the user can drag to change a width (LLFR-00851). The owner asked for this on 2026-12-30.

*Parent: HLFR-00260*

### LLFR-00852 Widths of the columns at the start
Until the user changes a width, the columns of the envelope images must fill the width of their table.

*Parent: HLFR-00260*

### LLFR-00824 Image replaced
When the user chooses another file for an image, the app must keep the variables of that image.

*Parent: HLFR-00258, HLFR-00259*

### LLFR-00825 Image removed
A click with the right mouse button on an image must open a menu with an option that removes it, with its variables.

*Parent: HLFR-00258*

### LLFR-00826 Variables without an index
When the user clicks a variable of an image while no index file is chosen, the app must ask for an index in a message.

Note: The envelope images tab has the button of the index too.

*Parent: HLFR-00259, HLFR-00067*

### LLFR-00827 Images of a removed configuration
When a configuration is removed from the filter, the app must remove its images.

Note: A change of the configuration variables removes all the configurations, so the app asks first, also when there are only images. The other configurations keep theirs.

*Parent: HLFR-00258*

### LLFR-00828 Files offered as an image
The dialog that opens an envelope image must offer only the `.fig` files.

Note: They are figures of MATLAB, saved with `savefig`.

*Parent: HLFR-00258*

### LLFR-00829 Figures read without MATLAB
The app must read the `.fig` files with its own libraries, without MATLAB.

Note: Both formats are read: the one of the current versions of MATLAB and the one before it. The format isn't documented, so a later version of MATLAB may change it. The owner decided this on 2026-12-30.

*Parent: HLFR-00258*

### LLFR-00830 Figures that are accepted
The app must accept as an envelope image only a figure with one flat plot that has numbers on one x-axis and one y-axis.

Note: The scale of the image comes from its axes, also when they are logarithmic or reversed.

*Parent: HLFR-00258, HLFR-00262*

### LLFR-00840 Image that can't be used
When the file chosen as an envelope image can't be used, the app must refuse it with a message that says why.

*Parent: HLFR-00258, HLFR-00067*

### LLFR-00831 Look of an image
The preview must show the lines, areas, contours, points, texts, legend and axes of a figure as MATLAB shows them.

Note: Small differences remain, such as the place of the numbers on the contours.

*Parent: HLFR-00261*

### LLFR-00832 Objects that aren't drawn
The preview must name below an image the kinds of objects of its figure that plat can't draw.

Note: For example, bars, error bars and arrows drawn over the figure.

*Parent: HLFR-00261, HLFR-00067*

### LLFR-00833 Images without points
The envelope filter file must hold each image as the user chose it, without the points of the preview.

Note: It is the whole content of the `.fig` file, which has the scale. The owner asked for this on 2026-12-30.

*Parent: HLFR-00262*

### LLFR-00834 Matrices of the images
The envelope filter file must hold the images in the cell matrices `envelope_images`, with one image in each row, and `envelope_figures`, with the content of the files.

Note: The columns of the first are the configuration, the number of the image, 1 or 2, the name of the file, the two variables and the row of the figure in the second. A figure that several images use is there once.

*Parent: HLFR-00262*

### LLFR-00835 Filter file without images
The app must open an envelope filter file without the matrices of LLFR-00834 as a filter that has no images.

Note: For example, a file saved before this version.

*Parent: HLFR-00262, HLFR-00021*

### LLFR-00848 Filter file with a third image
When an envelope filter file has a third image for a configuration, the app must open the file without that image.

Note: Only files saved while this feature was built can have one. The owner decided on 2026-12-30 that there are two.

*Parent: HLFR-00258, HLFR-00262*

### LLFR-00836 Preview that isn't possible
When the preview needs an index or a variable that is missing, the app must say in a message what is missing.

*Parent: HLFR-00261, HLFR-00067*

### LLFR-00837 Linear models of the preview
The preview must show only the linear models whose configuration in the index (LLFR-00118) is that of the line.

Note: The limits of the filter don't matter. The owner decided this on 2026-12-30.

*Parent: HLFR-00261*

### LLFR-00838 Linear models outside the axes
The preview must say below each image how many linear models are outside its axes, when there are any.

Note: They have no point.

*Parent: HLFR-00261*

### LLFR-00854 Look of the points
The points of the linear models on an envelope image must be green circles with a black border.

Note: It is the same in the preview and in the documents. The owner asked for this on 2026-12-30.

*Parent: HLFR-00261, HLFR-00263*

### LLFR-00839 Images side by side
The preview must show the images of the configuration side by side in one window, each with the name of its file.

*Parent: HLFR-00261*

## Summary table definition

### LLFR-00484 Title of the definition window
When the user clicks "Summary table definition", the app must open a window with the title "Summary table definition".

*Parent: HLFR-00158*

### LLFR-00485 Variables to choose
The summary table definition window must list the variables of the chosen index that aren't in the definition, with the search of LLFR-00142.

*Parent: HLFR-00159*

### LLFR-00486 Place of an added variable
The window must put each variable that the user adds at the end of the definition.

Note: The user adds with a button or drags the variables between the two lists.

*Parent: HLFR-00159*

### LLFR-00513 Variables dragged in the definition
When the user drops variables of the definition at another place of their list, the window must move them to that place.

Note: The variable at the top is the column next to the name of the linear model (HLFR-00164).

*Parent: HLFR-00165*

### LLFR-00514 Line of the new place
While the user drags variables of the definition over their list, the window must show a blue line at the place where they would go.

*Parent: HLFR-00165*

### LLFR-00515 Buttons of the order
The window must have two buttons that move the selected variables of the definition one place up and one place down.

*Parent: HLFR-00165*

### LLFR-00516 Moved variables still selected
After the user moves variables of the definition, the window must keep them selected.

*Parent: HLFR-00165*

### LLFR-00487 Removed variables
The window must let the user remove the selected variables from the definition.

*Parent: HLFR-00159*

### LLFR-00488 Definition without an index
The window must let the user remove the variables of an opened definition while no index file is chosen.

*Parent: HLFR-00159, HLFR-00160*

### LLFR-00489 Another index for the definition
When the user chooses another index file, the window must keep the variables of the definition.

*Parent: HLFR-00159*

### LLFR-00490 Buttons of the definition file
The window must show its new, save and open buttons with the icons and the style of those of the top panel.

*Parent: HLFR-00160*

### LLFR-00491 Name of the definition file
The summary table definition window must show the name of its definition file beside its new, save and open buttons.

Note: A click on it shows the file in its folder (LLFR-00179).

*Parent: HLFR-00160*

### LLFR-00492 Variables needed in a definition
The app must save a summary table definition only when it has at least one variable.

*Parent: HLFR-00160, HLFR-00161*

### LLFR-00493 Unsaved definition
When the definition has changes that aren't saved, its window must ask for confirmation before it starts a new one, opens one or closes.

*Parent: HLFR-00006, HLFR-00160*

### LLFR-00494 Name of the definition matrix
The cell matrix of a summary table definition file must have the name `summary_table_definition`, with the text `variable` in its first row and one variable in each other row.

*Parent: HLFR-00161*

### LLFR-00495 Invalid definition file
When a file opened as a summary table definition doesn't have the format of LLFR-00494, the app must refuse it with a message that says why.

*Parent: HLFR-00160, HLFR-00163, HLFR-00067*

### LLFR-00496 Prefix of the definition file
When the name that the user chooses for a summary table definition file doesn't start with `SummaryTableDefinition_`, the app must add `SummaryTableDefinition_` before it.

*Parent: HLFR-00162*

### LLFR-00497 Replacing a definition file
When the name of a summary table definition file, with its prefix (LLFR-00496), is that of an existing file, the app must ask for confirmation before it replaces the file.

*Parent: HLFR-00160*

## Custom analysis and criteria definition

### LLFR-00564 Custom analysis and criteria definition window
When the user clicks "Custom analysis and criteria", the app must open a window with the title "Custom analysis and criteria definition".

*Parent: HLFR-00169*

### LLFR-00534 Table of the custom analyses
The window must add a row at the end of its table for each analysis that the user adds with the button or drags to the table.

Note: The same analysis can be added several times.

*Parent: HLFR-00170*

### LLFR-00585 Custom analyses added with a double-click or Enter
When the user double-clicks an analysis or presses the Enter key in the list of analyses of the custom analysis and criteria definition window, the window must add the selected analyses to its table.

*Parent: HLFR-00170*

### LLFR-00563 Removed custom analyses
The window must let the user remove the selected rows of the table.

*Parent: HLFR-00170*

### LLFR-00535 Range without a limit
A smallest frequency of 0 and a largest frequency of `Inf` must mean no limit.

Note: A new row starts with them. The frequencies are in rad/s.

*Parent: HLFR-00171*

### LLFR-00582 Title of the text column
The column of the table with the text of the user must have the title "Suffix".

*Parent: HLFR-00172*

### LLFR-00583 Limits inside the range
The titles of the frequency columns must have the signs ≥ and ≤, which say that a frequency equal to a limit is inside the range.

*Parent: HLFR-00171*

### LLFR-00536 Frequency that is not valid
When the user leaves a frequency box whose text isn't zero, a positive number or `Inf`, the window must refuse it with a message that says why.

Note: The box then shows the earlier frequency. The frequencies are not rounded.

*Parent: HLFR-00171, HLFR-00067*

### LLFR-00573 Order of the frequencies
The app must save custom analyses only when the smallest frequency of each one is lower than its largest one.

*Parent: HLFR-00171, HLFR-00173*

### LLFR-00537 Text of a name
The app must put one space between the name of the original analysis and the text of the user.

Note: For example, `Poles map up to 5`.

*Parent: HLFR-00172*

### LLFR-00538 Length of the text
The app must save custom analyses only when the text of each one has from 1 to 40 characters.

*Parent: HLFR-00172, HLFR-00173*

### LLFR-00539 Repeated names
The app must save custom analyses only when their names are different.

Note: The names appear in the names of files and of columns, so uppercase letters, hyphens, underscores and the characters that a file name can't have don't make a name different.

*Parent: HLFR-00172, HLFR-00173*

### LLFR-00574 Message about the custom analyses
When the custom analyses or the criteria can't be saved, the app must name in a message each row with a problem and its reason.

*Parent: HLFR-00173, HLFR-00067*

### LLFR-00542 Unsaved custom analyses
When the custom analyses or the criteria have changes that aren't saved, their window must ask for confirmation before it starts a new file, opens a file or closes.

*Parent: HLFR-00006, HLFR-00173*

### LLFR-00570 Name of the custom analysis and criteria file
The window must show the name of its file beside its new, save and open buttons.

Note: Without a file it shows "New custom analyses and criteria". A click on the name shows the file in its folder (LLFR-00179).

*Parent: HLFR-00173*

### LLFR-00540 Name of the custom analysis matrix
The cell matrix of a custom analysis and criteria file must have the name `custom_analysis`, with titles in its first row and one custom analysis in each other row.

Note: The columns are the name, the original analysis, the smallest frequency and the largest frequency. A file that only has criteria has only the titles here.

*Parent: HLFR-00174*

### LLFR-00541 Invalid custom analysis and criteria file
When a file opened as a custom analysis and criteria file doesn't have the format of LLFR-00540 and LLFR-00603, the app must refuse it with a message that says why, except as in LLFR-00601.

*Parent: HLFR-00173, HLFR-00176, HLFR-00067*

### LLFR-00560 Prefix of the custom analysis and criteria file
When the name that the user chooses for a custom analysis and criteria file doesn't start with `CustomAnalysisAndCriteria_`, the app must add `CustomAnalysisAndCriteria_` before it, except as in LLFR-00600.

*Parent: HLFR-00175*

### LLFR-00561 Replacing a custom analysis and criteria file
When the name of a custom analysis and criteria file, with its prefix (LLFR-00560), is that of an existing file, the app must ask for confirmation before it replaces the file.

*Parent: HLFR-00173*

### LLFR-00565 Files offered as custom analyses
The dialogs that open a custom analysis and criteria file must offer only the `.mat` files whose names start with `CustomAnalysisAndCriteria_` or `CustomAnalysis_`.

Note: The files saved before the criteria were added start with `CustomAnalysis_`.

*Parent: HLFR-00173, HLFR-00176*

### LLFR-00599 Titles of the tabs
The tabs of the window must have the titles "Custom analyses" and "Criteria definition", in this order.

*Parent: HLFR-00185*

### LLFR-00600 Earlier prefix
When the name chosen for a custom analysis and criteria file starts with `CustomAnalysis_`, the app must replace this prefix with `CustomAnalysisAndCriteria_`.

*Parent: HLFR-00175*

### LLFR-00601 File without criteria
The app must open a custom analysis file without a matrix of criteria as one that has no criteria.

Note: For example, a file saved before the criteria were added.

*Parent: HLFR-00173, HLFR-00186*

### LLFR-00602 Contents needed in the file
The app must save a custom analysis and criteria file only when it has at least one custom analysis or one criterion.

*Parent: HLFR-00173*

### LLFR-00603 Name of the criteria matrix
The cell matrix with the criteria must have the name `criteria`, with titles in its first row and one KPI of an analysis in each other row.

Note: The columns are the analysis, the KPI, the satisfactory value, the unacceptable value, the result of a NaN, the result of an infinite value, and 1 or 0 for skipped criteria or not. An empty value of skipped criteria is `NaN`. The analysis is `Bode, Nichols`, `Step input`, `Maps` or the name of a custom analysis.

*Parent: HLFR-00186*

## Criteria definition

### LLFR-00604 Analyses without criteria
The criteria definition tab must list the analyses that have no criteria yet.

Note: The list has "Bode, Nichols", "Step input" and "Maps" once for the analyses that share their criteria, and each custom analysis that has a name.

*Parent: HLFR-00187, HLFR-00192*

### LLFR-00605 Ways to add criteria
The criteria definition tab must add the selected analyses when the user clicks its add button, double-clicks an analysis, presses the Enter key in the list or drags them to a table.

*Parent: HLFR-00187*

### LLFR-00606 Rows of an analysis
The tables must show below the name of each added analysis one row for each of its KPIs with criteria.

*Parent: HLFR-00187, HLFR-00188, HLFR-00189*

### LLFR-00607 Removed criteria
The criteria definition tab must let the user remove the criteria of the analyses that have a selected row.

*Parent: HLFR-00187*

### LLFR-00608 Columns of the criteria
The columns of the two tables must have the titles "KPI", "Satisfactory", "Unacceptable", "NaN", "Inf" and "Skip", with the sign of the comparison after the second and the third.

Note: The signs are ≥ and < in the "Greater is better" table, and ≤ and > in the other.

*Parent: HLFR-00189, HLFR-00190, HLFR-00191, HLFR-00203*

### LLFR-00609 Value that isn't valid
When the user leaves a box of the criteria whose text isn't a valid number, the window must refuse it with a message that says why.

Note: Only the damping can be negative. The box then shows the earlier value. An empty box is accepted until the file is saved (LLFR-00611).

*Parent: HLFR-00190, HLFR-00067*

### LLFR-00610 Values at the start
The two values of an added KPI must start empty.

*Parent: HLFR-00190*

### LLFR-00611 Values needed to save
The app must save criteria only when the two values of every KPI are filled, except as in LLFR-00638.

*Parent: HLFR-00190*

### LLFR-00612 Order of the two values
The app must save criteria only when the satisfactory value of each KPI is equal to or better than its unacceptable value, except as in LLFR-00638.

*Parent: HLFR-00190*

### LLFR-00613 NaN at the start
The result of a NaN must start as unacceptable.

*Parent: HLFR-00191*

### LLFR-00614 Infinite value at the start
The result of an infinite value must start as satisfactory in the "Greater is better" table and as unacceptable in the "Lower is better" table.

*Parent: HLFR-00191*

### LLFR-00638 Values of skipped criteria
The app must save skipped criteria whatever their two values are, also when these are empty.

*Parent: HLFR-00203*

### LLFR-00639 Look of skipped criteria
The row of skipped criteria must be grey, with its values kept and locked.

*Parent: HLFR-00203*

### LLFR-00640 Skip at the start
The tick box that skips criteria must start unticked, also for the criteria of a file without this column.

*Parent: HLFR-00203*

### LLFR-00615 Criteria of a removed custom analysis
When the user removes a custom analysis, the window must remove its criteria.

*Parent: HLFR-00187*

### LLFR-00616 Criteria of a renamed custom analysis
When the user changes the text of a custom analysis, the window must keep its criteria.

*Parent: HLFR-00187*

## Filtering panel

### LLFR-00095 Folder button of the filtering panel
The filtering panel must have a button that opens a dialog in which the user chooses the model folder.

*Parent: HLFR-00046*

### LLFR-00176 Icons of the choices
The buttons of the filtering panel that choose the model folder, the index and the envelope filter must show only the icons of an open folder, a list and a funnel, in this order, with their names in tips.

*Parent: HLFR-00046, HLFR-00048, HLFR-00055*

### LLFR-00177 Text without a choice
While the model folder, the index or the envelope filter isn't chosen, the filtering panel must show in place of its name a text that says which of them is missing.

*Parent: HLFR-00062*

### LLFR-00096 Repeated names in the model count
The number of models in the folder must count every plant linear model, including those that share a file name.

*Parent: HLFR-00047*

### LLFR-00182 Files offered as an index
The dialogs that open an index must offer only the `.mat` files whose names start with `Index_`.

*Parent: HLFR-00048, HLFR-00024*

### LLFR-00183 Files offered as an envelope filter
The dialogs that open an envelope filter must offer only the `.mat` files whose names start with `EnvFilter_`.

*Parent: HLFR-00055, HLFR-00021*

### LLFR-00097 Invalid index file
When the file chosen as the index doesn't have the format of HLFR-00016, the app must refuse it with a message that says why.

*Parent: HLFR-00048, HLFR-00024, HLFR-00067*

### LLFR-00098 Models compared by file name
The app must compare the models of the index with those of the folder by their file names.

*Parent: HLFR-00049, HLFR-00050, HLFR-00051*

### LLFR-00099 File names counted once
While an index file is chosen, each number of models that the app shows, except that of the folder, must count each file name once.

*Parent: HLFR-00049, HLFR-00050, HLFR-00051, HLFR-00057, HLFR-00060*

### LLFR-00100 Model list window
The model list window must have as its title the description of the number that the user clicked.

*Parent: HLFR-00052*

### LLFR-00164 Updated list
When the user clicks a number of models, the app must read the folder, the index file and the envelope filter file again before it shows the list.

*Parent: HLFR-00052*

### LLFR-00165 List that can't be updated
When the folder or a file can't be used any more at a click on a number (LLFR-00164), the app must keep the choices and the numbers as they were, with a message that says why.

*Parent: HLFR-00052, HLFR-00067*

### LLFR-00167 One window for each number
When the user clicks a number whose model list window is open, the app must replace that window with the updated one.

*Parent: HLFR-00052*

### LLFR-00101 One line for each model
The model list window must show each model in one line that holds its relative path, which ends with its file name.

*Parent: HLFR-00053*

### LLFR-00102 Models without a path
For a model that isn't in the chosen folder, the model list window must show only the file name.

*Parent: HLFR-00053*

### LLFR-00159 Copy the name of a model
A click with the right mouse button on a line of the model list window must open a menu with an option that copies the file name of the model.

*Parent: HLFR-00071*

### LLFR-00103 Search box
The model list window must have a search box directly below the list.

*Parent: HLFR-00054*

### LLFR-00104 Filter while typing
Each time the text in the search box changes, the model list window must show only the models that match the text.

*Parent: HLFR-00054*

### LLFR-00105 Empty search
When the search box is empty or has only spaces, the model list window must show all its models.

*Parent: HLFR-00054*

### LLFR-00106 No matching models
When no model matches the text in the search box, the model list window must show the text "No matching models".

*Parent: HLFR-00054*

### LLFR-00107 Text that is searched
The search must compare the typed text with the file name and the relative path of each model.

*Parent: HLFR-00054*

### LLFR-00108 Uppercase and lowercase in the search
The search must ignore the difference between uppercase and lowercase letters.

*Parent: HLFR-00054*

### LLFR-00109 Separators in the search
The search must ignore underscores, hyphens, dots and slashes in the typed text, and these characters and spaces in the names and paths.

*Parent: HLFR-00054*

### LLFR-00110 Search words
The search must split the typed text into search words at each space.

*Parent: HLFR-00054*

### LLFR-00111 Every search word matches
A model must match the search only when every search word matches it, in any order.

Note: For example, `lc1 flap15 2000` finds the models with load case 1, flaps 15 and altitude 2000 ft.

*Parent: HLFR-00054*

### LLFR-00112 Part of a name
A search word must match a model when it appears anywhere in the file name or the relative path.

*Parent: HLFR-00054*

### LLFR-00113 Typing errors
When no model matches the typed text exactly, a search word of 4 or more characters must also match a part of a name or path that differs from it by at most one wrong, missing or extra character for every full 4 characters of the word.

Note: In names made mostly of numbers, such as those of the GTM models, `alt2000` would otherwise also find `alt5000`.

*Parent: HLFR-00054*

### LLFR-00114 Order of the search results
The model list window must show the models whose file name starts with the first search word before the other models that match.

*Parent: HLFR-00054*

### LLFR-00115 Order of the choices
The filtering panel must let the user choose the model folder, the index and the envelope filter in any order.

*Parent: HLFR-00046, HLFR-00048, HLFR-00055*

### LLFR-00116 Invalid envelope filter file
When the file that the user chooses as an envelope filter, in the filtering panel or in the envelope filter window, doesn't have the format of HLFR-00042, HLFR-00043 and LLFR-00090, the app must refuse it with a message that says why.

*Parent: HLFR-00055, HLFR-00021, HLFR-00067*

### LLFR-00117 Envelope variables missing from the index
When the chosen index lacks a variable of the chosen envelope filter, the app must refuse the filter with a message that names the variable.

*Parent: HLFR-00055, HLFR-00067*

### LLFR-00118 Configuration of a model
The configuration of a model must be the one whose values equal the values of the model in the index, rounded to three decimals.

*Parent: HLFR-00056, HLFR-00059*

### LLFR-00119 Model without a configuration
The app must block a model whose configuration isn't in the chosen envelope filter.

*Parent: HLFR-00056, HLFR-00059*

### LLFR-00120 Comparison with the limits
The envelope filter must compare each value of the index, rounded to three decimals, with its limits, and accept a value equal to a limit.

*Parent: HLFR-00056*

### LLFR-00121 Tick boxes at the start
When the user chooses an envelope filter, the filtering panel must show all its tick boxes ticked.

*Parent: HLFR-00058*

### LLFR-00122 Tick boxes without models
The filtering panel must also show the tick boxes of the configurations that no model has.

*Parent: HLFR-00058*

### LLFR-00123 No index chosen
While neither an index file nor an envelope filter file is chosen, the app must pass every model of the folder, including those that share a file name.

*Parent: HLFR-00060*

### LLFR-00124 Models outside the index
While an index file is chosen, the app must pass only models that are in both the index and the folder.

*Parent: HLFR-00060*

### LLFR-00125 Numbers updated
Each time a choice of the filtering panel changes, the app must update the numbers of models that depend on it.

*Parent: HLFR-00049, HLFR-00050, HLFR-00051, HLFR-00057, HLFR-00060*

### LLFR-00126 Numbers without their file
While the index file or the envelope filter file that a number of HLFR-00061 depends on isn't chosen, the filtering panel must show in its place the number before it, except as in LLFR-00255.

*Parent: HLFR-00061, HLFR-00057, HLFR-00060*

### LLFR-00255 Envelope filter without an index
While an envelope filter file is chosen without an index file, the filtering panel must show a dash in place of the numbers of models that pass the envelope filter and the configuration filter.

*Parent: HLFR-00057, HLFR-00060*

### LLFR-00127 Tabs of the missing models
While an index file is chosen, the window that lists the models in both the index and the folder must have one tab for those models, one for the models missing from the folder and one for the models missing from the index, each with its number of models.

*Parent: HLFR-00050, HLFR-00051, HLFR-00052*

### LLFR-00160 Tab of the rejected models
While an envelope filter file is chosen, the window that lists the models passing the envelope filter must have one tab for those models and one for the models in both the index and the folder that the filter rejects, each with its number of models.

*Parent: HLFR-00072*

### LLFR-00161 Reason of a rejection
The menu of the right button (LLFR-00159) must have, for a model that the envelope filter rejects, an option that shows why the filter rejects it.

*Parent: HLFR-00073*

### LLFR-00162 Text of the reason
The reason of a rejection must name either each flight envelope variable whose value is outside its limits, with the value and the limit, or the configuration that the filter lacks or blocks.

*Parent: HLFR-00073*

### LLFR-00163 Tips of the numbers
The filtering panel must show the description of each number of models only as a tip, while the mouse is over the number.

*Parent: HLFR-00061*

### LLFR-00137 Blocks of the filtering panel
The filtering panel must show, separated by thin lines and in this order, one block for the folder, one for the index, one for the envelope filter and one for the configurations, each with its number of models at the right end of the line of its button or, for the configurations, of its title.

*Parent: HLFR-00061, HLFR-00046, HLFR-00048, HLFR-00055, HLFR-00058*

### LLFR-00166 Alignment of the numbers
The filtering panel must align the bottom of each number of models with the bottom of the button on its line.

*Parent: HLFR-00061*

### LLFR-00168 Alignment of the names
The app must align the bottom of the name of a chosen file or folder with the bottom of the button beside it.

*Parent: HLFR-00062, HLFR-00008, HLFR-00021, HLFR-00024, HLFR-00077*

### LLFR-00169 Width of the configurations box
The box that holds the tick boxes must have the width of the filter set list.

*Parent: HLFR-00058*

### LLFR-00184 Height of the configurations box
The box that holds the tick boxes must have a height of at most 110 pixels.

*Parent: HLFR-00058*

### LLFR-00179 Click on a name
When the user clicks the name of a chosen file or folder that is beside its button, the app must open a folder in Finder, in Explorer or in the file manager of another system, except as in HLFR-00156, HLFR-00177, HLFR-00210, LLFR-00442 and LLFR-00629.

*Parent: HLFR-00074*

### LLFR-00180 Folder that is opened
The folder that a click on a name opens (LLFR-00179) must be the chosen folder itself or, for a chosen file, the folder that holds it.

*Parent: HLFR-00074*

### LLFR-00181 File or folder that can't be shown
When the file or folder of a clicked name can't be shown, the app must say so in a message with its path.

*Parent: HLFR-00074, HLFR-00067*

### LLFR-00128 Names without paths
The filtering panel must show the names of the folder and of the files without the path that leads to them.

*Parent: HLFR-00062*

### LLFR-00156 Look of the names of files and folders
The app must show in blue and underlined the name of each file and folder that the user chose.

*Parent: HLFR-00062, HLFR-00008, HLFR-00021, HLFR-00024, HLFR-00064, HLFR-00077*

## Filter set

### LLFR-00129 Element of the filter set
An element of the filter set must hold the path of the model folder, the path of the index file, the path of the envelope filter file and the ticks of the configurations.

*Parent: HLFR-00063*

### LLFR-00130 Choices needed for the set
The filtering panel must enable the button that adds to the filter set only while a model folder is chosen and, with an envelope filter file, also an index file.

*Parent: HLFR-00063*

### LLFR-00131 Text of a set element
The filter set list must show for each element the names of its folder, its index file and its envelope filter file, and its ticked configurations.

*Parent: HLFR-00064*

### LLFR-00132 Position of the filter set
The filter set list must be the last part of the filtering panel, from top to bottom.

*Parent: HLFR-00064*

### LLFR-00143 Removed set elements
When the user clicks the remove button of the filter set, the app must remove only the elements that are selected in the list.

*Parent: HLFR-00068*

### LLFR-00133 Filter set file contents
The filter set file must hold all the elements of the filter set, in the order of the list.

*Parent: HLFR-00065*

### LLFR-00426 Extension of the filter set file
The filter set file must have the extension `.platfilter`.

*Parent: HLFR-00065*

### LLFR-00427 Filter set files of an earlier version
The dialog that opens a filter set must also offer the `.platbatch` files.

Note: The filter set was called filter batch before version 0.031. The contents of the file are the same.

*Parent: HLFR-00066*

### LLFR-00172 Icons of the filter set
Each button of the filter set must show only the icon of its function, with its name in a tip.

*Parent: HLFR-00063, HLFR-00065, HLFR-00066, HLFR-00068*

### LLFR-00134 Opened filter set
When the user opens a filter set file, the app must replace the filter set with that of the file.

*Parent: HLFR-00066*

## Analysis panel

### LLFR-00191 Lines between the analysis blocks
The analysis panel must separate its blocks with thin lines.

*Parent: HLFR-00075*

### LLFR-00192 Icon of the manager choice
The button that chooses the analysis model manager must show only the icon of a gear, with its name in a tip.

*Parent: HLFR-00076*

### LLFR-00193 Files offered as a manager
The dialog that opens an analysis model manager must offer only `.m` files.

*Parent: HLFR-00076*

### LLFR-00194 Tip of the manager button
While the mouse is over the button that chooses the analysis model manager, the app must show a tip that says that the file needs the methods `get_siso_model_names` and `get_siso_models`.

*Parent: HLFR-00076*

### LLFR-00195 File without the methods
When the file that the user chooses as the analysis model manager isn't a MATLAB class with the methods `get_siso_model_names` and `get_siso_models`, the app must refuse it with a message that says why, except as in LLFR-00246.

*Parent: HLFR-00076, HLFR-00067*

### LLFR-00196 Invalid list of SISO systems
When the method `get_siso_model_names` of the manager that the user chooses fails or returns something other than the matrix of LLFR-00205, the app must refuse the manager with a message that says why.

*Parent: HLFR-00076, HLFR-00067*

### LLFR-00246 Manager chosen without MATLAB
While no MATLAB is chosen, the app must accept an analysis model manager without reading it, except as in LLFR-00250.

*Parent: HLFR-00076*

### LLFR-00250 File that isn't a class
While no MATLAB is chosen, the app must refuse as the analysis model manager a file without a `classdef` line, with a message that says why.

*Parent: HLFR-00076, HLFR-00067*

### LLFR-00247 SISO systems without MATLAB
While no MATLAB is chosen, the block of the SISO systems must show, for the chosen manager, a text that says that the list needs MATLAB.

*Parent: HLFR-00078*

### LLFR-00197 Refused manager
When the app refuses the manager that the user chooses or can't start MATLAB to read it, the analysis panel must keep the manager and the SISO systems that it showed before.

*Parent: HLFR-00076*

### LLFR-00198 Set emptied by another manager
When the app starts to use another analysis model manager that the user chose, it must empty the analysis set.

Note: A manager that is refused (LLFR-00197) leaves the set as it was.

*Parent: HLFR-00205*

### LLFR-00643 Cancel of the warning about the manager
When the user cancels the warning of HLFR-00212, the app must keep the earlier manager and the analysis set.

*Parent: HLFR-00212*

### LLFR-00644 No warning about the manager
The app must take the manager without a warning when the analysis set is empty or already has the analyses of that manager.

*Parent: HLFR-00212*

### LLFR-00645 Cases kept with another manager
When the user chooses another analysis model manager, the app must keep the cases of the execution batch.

*Parent: HLFR-00205*

### LLFR-00199 Start of MATLAB
The app must start MATLAB in the background the first time that it reads an analysis model manager.

*Parent: HLFR-00076*

### LLFR-00200 One MATLAB for all the managers
The app must read every analysis model manager with the same MATLAB, from its start until the app closes it.

Note: The app closes it with itself, when the user chooses another MATLAB (LLFR-00244) and when the user pauses or cancels the execution (LLFR-00326).

*Parent: HLFR-00076*

### LLFR-00870 MATLAB without the Documents folder
On macOS, the app must start MATLAB with the temporary folder of the app as its user folder.

Note: MATLAB opens its user folder when it starts, which is usually in Documents, and macOS then asks the user to let plat open Documents. The functions that the user keeps only in that folder aren't on the path of this MATLAB, and a `startup.m` that is only there doesn't run. A user folder that the user set in `MATLAB_USERWORKDIR` isn't used either.

*Parent: HLFR-00076*

### LLFR-00201 MATLAB that can't be started
When MATLAB can't be started, the app must say so in a message with the reason.

*Parent: HLFR-00076, HLFR-00067*

### LLFR-00235 New try to start MATLAB
After MATLAB couldn't be started, the app must try to start it again the next time that it reads an analysis model manager.

*Parent: HLFR-00076*

### LLFR-00202 Filtering panel without MATLAB
While MATLAB can't be started, every function of the filtering panel must stay available to the user.

*Parent: HLFR-00076*

### LLFR-00203 Text without a manager
While no analysis model manager is chosen, the analysis panel must show in place of its name a text that says that it is missing.

*Parent: HLFR-00077*

### LLFR-00204 Manager name without its path
The analysis panel must show the name of the manager file without the path that leads to it.

*Parent: HLFR-00077*

### LLFR-00205 Source of the SISO systems
The app must take the SISO systems from the cell matrix that the method `get_siso_model_names` returns, which has in each row the name of a SISO system and its type, `broken loop` or `command`.

*Parent: HLFR-00078*

### LLFR-00206 Order of the SISO systems
The list of SISO systems must follow the order of the rows of the matrix of LLFR-00205.

*Parent: HLFR-00078*

### LLFR-00207 Sign of loading
While the app reads the chosen manager, the block of the SISO systems must show a text that says that they are loading.

*Parent: HLFR-00078*

### LLFR-00208 App usable while loading
While the app reads a manager, every function of the filtering panel must stay available to the user.

*Parent: HLFR-00078*

### LLFR-00209 Selection with the keyboard
The lists of SISO systems and of analyses must select several items with the Ctrl and Shift keys.

Note: The Ctrl key is Cmd on macOS.

*Parent: HLFR-00089, HLFR-00082*

### LLFR-00210 No SISO system selected
While no SISO system is selected, the list of analyses must be empty.

*Parent: HLFR-00079*

### LLFR-00211 Names and order of the analyses
The list of analyses must show the available original ones with the names "Step input", "Ramp input", "Bode", "Nichols", "Poles map" and "Pole-zero map", in this order.

*Parent: HLFR-00079, HLFR-00080, HLFR-00081*

### LLFR-00576 Custom analysis and criteria file that is already open
When the file that the user clicks is already open in the custom analysis and criteria definition window, the app must bring that window to the front with its changes.

*Parent: HLFR-00177*

### LLFR-00566 Icon of the custom analysis choice
The button that chooses the custom analysis and criteria file must show only the icon of an arrow over a curve, with its name in a tip.

*Parent: HLFR-00176*

### LLFR-00571 Text without custom analyses
While no custom analysis and criteria file is chosen, the analysis panel must show in place of its name a text that says so.

*Parent: HLFR-00176*

### LLFR-00567 Custom analysis and criteria file removed
The analysis panel must have a button that removes the choice of the custom analysis and criteria file.

*Parent: HLFR-00176*

### LLFR-00568 Set kept with other custom analyses
When the user chooses another custom analysis and criteria file or removes the choice, the app must keep the analysis set.

*Parent: HLFR-00176, HLFR-00084*

### LLFR-00562 Custom analyses saved again
When the custom analysis and criteria definition window saves the file that the analysis panel uses, the panel must show the custom analyses that the file has now.

*Parent: HLFR-00176*

### LLFR-00545 Place of the custom analyses
The list of analyses must show the custom analyses after the original ones, in the order of their file.

*Parent: HLFR-00079, HLFR-00080, HLFR-00081*

### LLFR-00544 File of a custom analysis
An element of the analysis set with a custom analysis must also hold the path of its custom analysis and criteria file.

*Parent: HLFR-00085*

### LLFR-00546 Custom analysis of the same name
When the user adds a custom analysis whose manager, SISO system and name are those of an element of the set, the new element must take the place of the old one.

Note: For example, from another custom analysis and criteria file. The names are compared as in LLFR-00539.

*Parent: HLFR-00083*

### LLFR-00549 Custom analysis that no longer exists
When the file of a custom analysis lacks it or can't be used, the analysis set list must show the word "unavailable" at the end of its element.

*Parent: HLFR-00084*

### LLFR-00543 Custom analyses in the session
The session file must also hold the path of the chosen custom analysis and criteria file.

Note: A file that moved is asked about as in LLFR-00009, also for an analysis set file.

*Parent: HLFR-00004, HLFR-00005*

### LLFR-00569 Message about custom analyses
When a custom analysis and criteria file of an opened session file or analysis set file can't be used, the app must say why in a message.

Note: The rest of the file is opened.

*Parent: HLFR-00005, HLFR-00088, HLFR-00067*

### LLFR-00253 Width of the list of analyses
The list of analyses must have half the width of the list of SISO systems.

*Parent: HLFR-00079*

### LLFR-00212 Analyses still selected
When the selection of SISO systems changes, the list of analyses must keep selected the analyses that were selected and are still listed.

*Parent: HLFR-00082*

## Analysis set

### LLFR-00213 Add button of the analysis set
The analysis panel must enable the button that adds to the analysis set only while at least one analysis is selected.

*Parent: HLFR-00083*

### LLFR-00252 Analyses dropped on the set
When the user drops on the analysis set list the analyses that were dragged from the list of analyses, the app must add the selected analyses of the selected SISO systems to the analysis set.

*Parent: HLFR-00083*

### LLFR-00584 Analyses chosen with a double-click or Enter
When the user double-clicks an analysis or presses the Enter key in the list of analyses, the app must add the selected analyses of the selected SISO systems to the analysis set.

*Parent: HLFR-00083*

### LLFR-00214 One element for each analysis
When the user adds to the analysis set, the app must form one element for each combination of a selected SISO system and a selected analysis, except as in LLFR-00215.

*Parent: HLFR-00083, HLFR-00085*

### LLFR-00215 Repeated element
The analysis set must hold each combination of manager, SISO system and analysis only once.

*Parent: HLFR-00083*

### LLFR-00216 Place of the new elements
The app must put the elements that the user adds at the end of the analysis set.

*Parent: HLFR-00083, HLFR-00084*

### LLFR-00217 Data of an element
An element of the analysis set must hold the path of the manager file, the name of the SISO system and the name of the analysis.

*Parent: HLFR-00085*

### LLFR-00218 Text of an element of the analysis set
The analysis set list must show for each element the name of the manager file without `.m`, the name of the SISO system and the name of the analysis, in this order, separated by commas.

Note: For example, `vs_analysis_model_manager, BL_at_elevator, Nichols`.

*Parent: HLFR-00084*

### LLFR-00219 Managers of an opened set
When the user opens an analysis set or a session, the app must read the managers of its analysis set and of its cases while a MATLAB is chosen.

*Parent: HLFR-00084, HLFR-00088, HLFR-00005*

### LLFR-00220 Unavailable element
When a manager that the app has read doesn't have the SISO system of an element, the analysis set list must show the word "unavailable" at the end of that element.

*Parent: HLFR-00084*

### LLFR-00234 Element of a manager that can't be used
When the manager of an element can't be used (LLFR-00236), the analysis set list must show the word "unavailable" at the end of that element.

*Parent: HLFR-00084*

### LLFR-00597 Height of the lines of the sets
When the width of the filter set list or of the analysis set list changes, the app must fit the height of each of its elements to its text.

Note: For example, an element that needed two lines of text in a narrow panel takes only one in a wide panel.

*Parent: HLFR-00064, HLFR-00084*

### LLFR-00221 Removed elements of the analysis set
When the user clicks the remove button of the analysis set, the app must remove only the elements that are selected in the list.

*Parent: HLFR-00086*

### LLFR-00222 Icons of the analysis set
Each button of the analysis set must show only the icon of its function, with its name in a tip.

*Parent: HLFR-00083, HLFR-00086, HLFR-00087, HLFR-00088*

### LLFR-00223 Analysis set file contents
The analysis set file must hold all the elements of the analysis set, in the order of the list.

*Parent: HLFR-00087*

### LLFR-00224 Opened analysis set
When the user opens an analysis set file, the app must replace the analysis set with that of the file.

*Parent: HLFR-00088*

### LLFR-00646 Manager of an opened analysis set
When the user opens an analysis set file or a session file whose set has another manager than the analysis panel, the app must put the manager of the set in the panel.

*Parent: HLFR-00205, HLFR-00088, HLFR-00005*

### LLFR-00647 Opened set with several managers
From an opened analysis set with several managers, the app must keep only the analyses of the manager of the panel or, when it has none of them, of the manager of its first element.

Note: For example, a set saved before version 0.033.

*Parent: HLFR-00205, HLFR-00088, HLFR-00005*

### LLFR-00648 Message about the managers left out
When the app leaves analyses out of an opened set (LLFR-00647), it must name their managers in a message.

*Parent: HLFR-00205, HLFR-00067*

### LLFR-00649 Elements dragged in a set
When the user drops elements of the filter set or of the analysis set at another place of their list, the app must move the selected elements to that place.

Note: The new order is an unsaved change. The cases that are already in the execution batch keep theirs.

*Parent: HLFR-00206, HLFR-00207*

### LLFR-00650 Line of the new place of the elements
While the user drags elements over their set, the app must show a blue line at the place where they would go.

*Parent: HLFR-00206, HLFR-00207*

### LLFR-00651 Moved elements still selected
After the user moves elements of a set, the app must keep them selected.

*Parent: HLFR-00206, HLFR-00207*

### LLFR-00652 Order of the sets during the execution
While the execution runs, the app must keep the order of the two sets.

*Parent: HLFR-00206, HLFR-00207, HLFR-00106*

### LLFR-00225 Invalid analysis set file
When the file opened as an analysis set doesn't have the contents of LLFR-00223, the app must refuse it with a message that says why.

*Parent: HLFR-00088, HLFR-00067*

### LLFR-00226 Unsaved analysis set
When the analysis set has changes that are saved neither in an analysis set file nor in a session file, the app must ask for confirmation before it opens an analysis set file.

*Parent: HLFR-00006, HLFR-00088*

### LLFR-00227 Moved manager
When the path of a manager held in an opened analysis set file doesn't exist, the app must ask the user where the file is.

Note: LLFR-00009 and LLFR-00010 say the same for a session file.

*Parent: HLFR-00088*

### LLFR-00228 Missing manager not found
When the user doesn't say where a missing manager is (LLFR-00227), the app must keep the analysis set as it was before the opening.

*Parent: HLFR-00088*

## Analysis panel in the session

### LLFR-00229 New session clears the analysis panel
When the user clicks "New session", the app must clear every choice of the analysis panel and the analysis set.

*Parent: HLFR-00003*

### LLFR-00230 Analysis panel in the session file
The session file must also hold the path of the analysis model manager and the elements of the analysis set.

*Parent: HLFR-00004*

### LLFR-00231 Analysis panel restored
When the user opens a session file, the app must replace the analysis model manager and the analysis set with those of the file.

*Parent: HLFR-00005*

### LLFR-00236 Session with a manager that can't be used
When the manager of an opened session file can't be used, the app must open the rest of the session.

Note: A manager can't be used when MATLAB can't be started, when its file lacks the methods (LLFR-00195) or when its list of SISO systems isn't valid (LLFR-00196).

*Parent: HLFR-00005*

### LLFR-00237 Manager that can't be used in the panel
When the manager of an opened session file, or one chosen without MATLAB (LLFR-00246), can't be used (LLFR-00236), the analysis panel must show the name of that manager with an empty list of SISO systems.

*Parent: HLFR-00005, HLFR-00077, HLFR-00078*

### LLFR-00238 Message about a manager that can't be used
When a manager of an opened session file or analysis set file, or one chosen without MATLAB (LLFR-00246), can't be used (LLFR-00236), the app must say why in a message.

*Parent: HLFR-00005, HLFR-00088, HLFR-00067*

### LLFR-00232 Session file without the analysis panel
When an opened session file holds neither a manager nor an analysis set, the app must clear the manager and the analysis set.

Note: For example, a session file saved before the analysis panel was built.

*Parent: HLFR-00005*

### LLFR-00233 Unsaved analysis choices
When the analysis model manager or the analysis set differ from those of the last saved or opened session, or from the empty initial state when there is none, the app must ask for confirmation before it starts a new session or opens a session.

*Parent: HLFR-00006*

## Execute panel

### LLFR-00256 Title of the execute panel
The execute panel must show the title "Execute" at its top.

*Parent: HLFR-00092*

### LLFR-00257 Lines between the execute blocks
The execute panel must separate its blocks with thin lines.

*Parent: HLFR-00092*

### LLFR-00389 Alignment of the options
The execute panel must align the left of its tick boxes with the left of its titles and of the button of the output folder.

*Parent: HLFR-00092*

### LLFR-00258 Icon of the output folder
The button that chooses the output folder must show only the icon of an open folder, with its name in a tip.

*Parent: HLFR-00093*

### LLFR-00259 Text without an output folder
While no output folder is chosen, the execute panel must show in place of its name a text that says that it is missing.

*Parent: HLFR-00093*

### LLFR-00260 Output folder name without its path
The execute panel must show the name of the output folder without the path that leads to it.

*Parent: HLFR-00093*

### LLFR-00261 Options at the start
The option of the PNG files must start ticked and the other options of the execute panel unticked, also in a new session.

*Parent: HLFR-00095, HLFR-00130*

### LLFR-00262 Tick boxes of the options
The block of the options must show one tick box for each option, in this order: PNG files, analysis data and reuse of the SISO matrices.

*Parent: HLFR-00095, HLFR-00130, HLFR-00116*

### LLFR-00263 One case for each configuration
When the user adds cases, the app must form one for each ticked configuration of each element of the filter set that has an envelope filter.

*Parent: HLFR-00108*

### LLFR-00264 Element without an envelope filter
When the user adds cases, the app must form one, with all the models that pass, for each element of the filter set without an envelope filter.

*Parent: HLFR-00108*

### LLFR-00265 Analyses of a case
The execution batch must show below each case all its analyses, joined to it by lines.

*Parent: HLFR-00098*

### LLFR-00266 Order of the cases
The app must put the cases that the user adds at the end of the list, in the order of the filter set and, within each element, of its configurations.

*Parent: HLFR-00098, HLFR-00108*

### LLFR-00267 Repeated case
The execution batch must hold each case only once.

Note: A case that is added again keeps its place, its color and its check marks. The same configuration with other analyses is another case.

*Parent: HLFR-00098, HLFR-00108*

### LLFR-00268 Text without cases
While there is no case, the execute panel must show in place of the list a text that says what is missing.

*Parent: HLFR-00098*

### LLFR-00269 Text of a case
The names on the line of a case must be without paths and extensions, separated by commas.

Note: For example, `vs_analysis_model_manager, EnvFilter_new, FlapsLIB_pos30`. The tip of the line has the paths of the files and of the model folder.

*Parent: HLFR-00155, HLFR-00098*

### LLFR-00684 Case with several managers
The line of a case with several analysis model managers must join their names with a plus sign.

Note: For example, a case of a session saved before version 0.033.

*Parent: HLFR-00155*

### LLFR-00685 Case without an envelope filter
The line of a case without an envelope filter must show the name of its index file or, without one, of its model folder in place of the filter and the configuration.

Note: A model folder that is a whole disk, such as `D:\`, counts as `models`.

*Parent: HLFR-00155*

### LLFR-00270 Cases kept
Each time the filter set or the analysis set changes, the app must keep the execution batch as it is.

*Parent: HLFR-00098*

### LLFR-00271 State at the start
A case must wait for the execution from the moment it enters the list.

Note: The cases of an opened session wait too, because the session file doesn't hold the states.

*Parent: HLFR-00099*

### LLFR-00277 Color of the analyses
The background color of a case must also cover its analyses.

*Parent: HLFR-00099*

### LLFR-00278 Analyses of an added case
Each case must hold all the analyses that the analysis set has when the user adds it.

*Parent: HLFR-00108*

### LLFR-00279 Add button of the execution batch
The execute panel must enable the button that adds cases only while the two sets form at least one.

*Parent: HLFR-00108*

### LLFR-00280 Icons of the execution batch
The buttons that add and remove cases must show only the icons of the sets for the same functions, with their names in tips.

*Parent: HLFR-00108, HLFR-00109*

### LLFR-00281 Removed cases
When the user clicks the remove button of the execution batch, the app must remove only the cases that are selected in the list.

*Parent: HLFR-00109*

### LLFR-00282 Whole case selected
A click on any line of a case must select the whole case.

Note: The Ctrl and Shift keys select several cases. The Ctrl key is Cmd on macOS.

*Parent: HLFR-00109*

### LLFR-00283 Remove with the right button
A click with the right mouse button on a line of the filter set, of the analysis set or of the execution batch must open a menu with an option that removes the selected lines.

*Parent: HLFR-00068, HLFR-00086, HLFR-00109*

### LLFR-00284 Right button on another line
When the user clicks with the right mouse button on a line that isn't selected, the app must select only that line.

*Parent: HLFR-00068, HLFR-00086, HLFR-00109*

### LLFR-00577 Remove all button
The filter set, the analysis set and the execution batch must each have a button that removes all their lines.

*Parent: HLFR-00068, HLFR-00086, HLFR-00109*

### LLFR-00581 Icon of the remove all buttons
The buttons that remove all the lines must show only the icon of a trash can, with their names in tips.

*Parent: HLFR-00068, HLFR-00086, HLFR-00109*

### LLFR-00578 Remove all with the right button
The menu of the right button (LLFR-00283) must have an option "Remove all" that does the same as the button of LLFR-00577.

*Parent: HLFR-00068, HLFR-00086, HLFR-00109*

### LLFR-00579 Question before removing all
The app must ask for confirmation before it removes all the lines.

Note: The question says how many lines there are. No file is deleted.

*Parent: HLFR-00068, HLFR-00086, HLFR-00109*

### LLFR-00580 Remove all available
The app must enable the button of LLFR-00577 only while its list has lines, except as in LLFR-00299.

*Parent: HLFR-00068, HLFR-00086, HLFR-00109*

### LLFR-00401 Remove an analysis with the right button
The menu of the right button (LLFR-00283) on an analysis of a case must have an option that removes that analysis from that case only.

*Parent: HLFR-00133*

### LLFR-00405 Text of the option that removes an analysis
The option that removes an analysis from a case must have the text "Remove" followed by the name of the SISO system and the name of the analysis.

Note: For example, "Remove BL_at_elevator, Nichols".

*Parent: HLFR-00133*

### LLFR-00402 Remove option on an analysis
On an analysis of a case, the option of the menu that removes the selected cases must have the text "Remove case".

*Parent: HLFR-00133, HLFR-00109*

### LLFR-00403 Case without one of its analyses
When the user removes an analysis from a case, the case must wait for the execution again, except when it becomes equal to another case of the list.

Note: Only one of the two equal cases stays (LLFR-00267), with the state of the other case.

*Parent: HLFR-00133, HLFR-00099*

### LLFR-00404 Last analysis of a case
When the user removes the last analysis of a case, the app must remove the case.

*Parent: HLFR-00133*

### LLFR-00394 Disable with the right button
When a selected case is enabled, the menu of the right button of the execution batch (LLFR-00283) must have an option that disables the selected cases.

*Parent: HLFR-00131*

### LLFR-00395 Enable with the right button
When a selected case is disabled, the menu of the right button of the execution batch (LLFR-00283) must have an option that enables the selected cases.

*Parent: HLFR-00131*

### LLFR-00396 State of an enabled case
When the user enables a case, the app must show it again in the state that it had.

*Parent: HLFR-00131, HLFR-00099*

### LLFR-00527 Cases dragged in the execution batch
When the user drops cases of the execution batch at another place of the list, the app must move the selected cases to that place.

Note: Each one keeps its state, its check marks and whether it is disabled. The order is part of the session (LLFR-00272), so a new one is an unsaved change (LLFR-00275).

*Parent: HLFR-00168*

### LLFR-00528 Line of the new place of the cases
While the user drags cases over the execution batch, the app must show a blue line at the place where they would go.

Note: The line is always between two cases, or at an end of the list.

*Parent: HLFR-00168*

### LLFR-00529 Case dragged by an analysis
When the user drags the line of an analysis, the app must move its whole case.

Note: The analyses keep their order inside the case.

*Parent: HLFR-00168*

### LLFR-00530 Order during the execution
While the execution runs, the app must keep the order of the cases.

Note: The user can change it after a pause.

*Parent: HLFR-00168, HLFR-00106*

### LLFR-00531 Order of the execution
The execution must run the cases in the order of the list.

Note: First come the SISO matrices of all of them (LLFR-00424).

*Parent: HLFR-00168, HLFR-00100*

### LLFR-00596 Icons of the execution batch file
The buttons that save and open the execution batch must show only the icons of the sets for the same functions, with their names in tips.

*Parent: HLFR-00181, HLFR-00182*

### LLFR-00586 Name of the execution batch matrix
The cell matrix of an execution batch file must have the name `execution_batch`, with titles in its first row and one analysis of a case in each other row.

Note: The columns are the number of the case, 1 or 0 for a disabled or an enabled case, the model folder, the index, the envelope filter, the configuration, the analysis model manager, the SISO system, the analysis and the custom analysis and criteria file. The files and the folder are there with their full paths.

*Parent: HLFR-00183*

### LLFR-00587 Files offered as an execution batch
The dialog that opens an execution batch must offer only the `.mat` files whose names start with `ExecutionBatch_`.

*Parent: HLFR-00182*

### LLFR-00588 Prefix of the execution batch file
When the name that the user chooses for an execution batch file doesn't start with `ExecutionBatch_`, the app must add `ExecutionBatch_` before it.

*Parent: HLFR-00184*

### LLFR-00592 Replacing an execution batch file
When the name of an execution batch file, with its prefix (LLFR-00588), is that of an existing file, the app must ask for confirmation before it replaces the file.

*Parent: HLFR-00181*

### LLFR-00590 Opened execution batch
When the user opens an execution batch file, the app must replace the execution batch with that of the file.

Note: All its cases wait for the execution, as in LLFR-00271.

*Parent: HLFR-00182*

### LLFR-00589 Invalid execution batch file
When a file opened as an execution batch doesn't have the format of LLFR-00586, the app must refuse it with a message that says why.

*Parent: HLFR-00182, HLFR-00067*

### LLFR-00591 Unsaved execution batch
When the execution batch has changes that are saved neither in an execution batch file nor in a session file, the app must ask for confirmation before it opens an execution batch file.

*Parent: HLFR-00006, HLFR-00182*

### LLFR-00593 Moved files of an execution batch
When a path held in an opened execution batch file doesn't exist, the app must ask the user where the file or folder is.

*Parent: HLFR-00182*

### LLFR-00594 Missing file of an execution batch
When the user doesn't say where a missing file or folder is (LLFR-00593), the app must keep the execution batch as it was before the opening.

*Parent: HLFR-00182*

### LLFR-00285 Titles of the columns
The columns of the execution batch must have the titles "Case", "Linear models", "SISO matrix" and "PNG", in this order.

*Parent: HLFR-00107*

### LLFR-00510 Text of an analysis of a case
The line of each analysis of a case must have the name of the SISO system and the name of the analysis, separated by a comma.

*Parent: HLFR-00098*

### LLFR-00512 Width of an analysis of a case
The text of each analysis of a case must have the full width of the execution batch.

*Parent: HLFR-00098*

### LLFR-00286 Check marks
The execution batch must show a check mark in the column of the SISO matrix or of the PNG files of a case from the moment that those files are created.

*Parent: HLFR-00107*

### LLFR-00287 Case that is done
A case must be done when its SISO matrix, its partial KPI matrix and the files of its ticked options are created.

*Parent: HLFR-00099, HLFR-00107*

### LLFR-00390 Column of the PNG files without the option
When the execution runs a case while the option of the PNG files is unticked, the column of the PNG files of that case must stay empty.

*Parent: HLFR-00107, HLFR-00111*

### LLFR-00333 Linear models of a case
The execution batch must show for each case the number of linear models that pass its filters.

Note: These are the ones that the app sends to the analysis model manager.

*Parent: HLFR-00098*

### LLFR-00334 Linear models that can't be counted
When the files of a case can't be used, the execution batch must show a dash in place of its number of linear models.

*Parent: HLFR-00098*

### LLFR-00335 Linear models counted again
When the user clicks the play button or ticks the reuse box, the app must count again the linear models of the waiting cases.

*Parent: HLFR-00098*

## Execution

### LLFR-00288 Place of the execution buttons
The execute panel must show the play, pause and cancel buttons as icons directly below the title of the execution batch.

*Parent: HLFR-00100, HLFR-00101, HLFR-00103*

### LLFR-00424 SISO matrices before the analyses
The execution must create the SISO matrices of all the cases before it runs the analyses of any case.

Note: The work in MATLAB is then done all at once. A case shows the check mark of its SISO matrix and waits while the others are created. The owner decided this on 2026-12-27.

*Parent: HLFR-00121, HLFR-00112*

### LLFR-00425 SISO matrices kept by a pause
When the play button continues a paused execution, the app must use the SISO matrices that this execution already created.

*Parent: HLFR-00102*

### LLFR-00289 Case interrupted by a pause
When the user pauses the execution, the app must return the case that is running to its waiting state at once, without the check mark of the PNG files.

*Parent: HLFR-00101, HLFR-00102*

### LLFR-00290 Cases run after a pause
After a pause, the play button must run only the cases that wait for the execution.

Note: A case that was interrupted during its SISO matrix or its analyses starts that part again, and those that the user added after the pause run too.

*Parent: HLFR-00102*

### LLFR-00291 Cases after a cancel
When the user cancels the execution, the app must return every case to its waiting state, without check marks other than those of the reused SISO matrices.

*Parent: HLFR-00103*

### LLFR-00292 Files after a cancel
When the user cancels the execution, the app must keep the files that it created.

*Parent: HLFR-00103*

### LLFR-00293 Pause button available
The pause button must be available only while the execution runs.

*Parent: HLFR-00101*

### LLFR-00294 Cancel button available
The cancel button must be available only while the execution runs or is paused.

*Parent: HLFR-00103*

### LLFR-00295 Execution again
When every enabled case has ended, the play button must run all the enabled cases again.

*Parent: HLFR-00100*

### LLFR-00397 Cases that the play button runs
The app must leave the disabled cases out of those that the play button runs.

*Parent: HLFR-00132*

### LLFR-00296 What the execution needs
The execution must be unable to start while no MATLAB is chosen, no output folder is chosen or the list has no enabled case.

*Parent: HLFR-00104*

### LLFR-00297 Look of the play button
While the execution can't start (LLFR-00296), the play button must look unavailable.

*Parent: HLFR-00104*

### LLFR-00408 Files that can be cleared
The app must count as files of earlier executions only the SISO matrices, the partial KPI matrices, the analysis data and the PNG files of the analyses and of the envelope images that are in the subfolders of the output folder with the names that an execution gives.

Note: These names have the name of the subfolder after the prefix of a `.mat` file, and a date at the end. Only a SISO matrix can have no date (LLFR-00318).

*Parent: HLFR-00136*

### LLFR-00409 Files moved to the trash
The app must move the files that it clears to the trash of the operating system.

*Parent: HLFR-00136*

### LLFR-00410 Subfolders left empty
After it clears files, the app must remove the subfolders that are left empty.

*Parent: HLFR-00136*

### LLFR-00411 Cancel of the question about the files
When the user cancels the question about the files of earlier executions, the app must leave everything as it was before the click on the play button.

*Parent: HLFR-00136*

### LLFR-00412 Files of the cases that don't run again
The app must keep the files of the cases of the list that don't run now, whatever the user answers.

*Parent: HLFR-00136*

### LLFR-00413 No question after a pause
When the play button continues a paused execution, the app must keep all the files without a question.

*Parent: HLFR-00136, HLFR-00102*

### LLFR-00414 File that can't be cleared
When a file can't be moved to the trash, the app must say so in a message in place of starting the execution.

*Parent: HLFR-00136, HLFR-00067*

### LLFR-00415 Number of files in the question
The question about the files of earlier executions must say how many files would be cleared and, while the reuse is ticked, how many SISO matrices will be reused.

*Parent: HLFR-00136, HLFR-00137*

### LLFR-00866 Question about the files before the versions
The app must ask the question about the files of earlier executions before it reads the current versions of what the cases reuse.

Note: The versions may have to wait for the start of MATLAB. When there are more files to clear after the answer "Create again", the question comes again after it, with the new numbers (LLFR-00415).

*Parent: HLFR-00136, HLFR-00137*

### LLFR-00867 Question without a progress window
While the app asks the question about the files of earlier executions, the progress windows of the execution and of the full run must be hidden.

*Parent: HLFR-00136, HLFR-00120, HLFR-00224*

### LLFR-00868 Files cleared after the last question
The app must clear the files of earlier executions only after the user has answered all the questions of the start.

Note: A cancel of the question of HLFR-00214 then leaves the files as they were (LLFR-00676).

*Parent: HLFR-00136*

### LLFR-00298 Check marks of a failed case
A failed case must keep the check marks that it got before it failed.

*Parent: HLFR-00105*

### LLFR-00299 Controls during the execution
While the execution runs, the app must disable every control that changes the sets, the cases, the output folder, the options, the session or the MATLAB.

*Parent: HLFR-00106*

### LLFR-00300 Closing during the execution
When the user closes the app during an execution, the app must ask for confirmation before it cancels the execution.

*Parent: HLFR-00103*

### LLFR-00301 Files always saved
The execution must save the SISO matrix and the partial KPI matrix of each case whatever the options are.

*Parent: HLFR-00114, HLFR-00122*

### LLFR-00302 DELETED
DELETED

### LLFR-00329 Reason of a failed case
The tip of a failed case must say why it failed.

*Parent: HLFR-00105, HLFR-00067*

### LLFR-00330 Message about the failed cases
When an execution ends with failed cases, the app must list them with their reasons in a message.

*Parent: HLFR-00105, HLFR-00067*

### LLFR-00331 MATLAB that can't be started for the execution
When MATLAB can't be started, the app must stop the execution with a message that says why.

*Parent: HLFR-00100, HLFR-00067*

### LLFR-00332 Sign of the running case
While the app creates the SISO matrix or the PNG files of a case, their column must show three dots.

*Parent: HLFR-00107*

### LLFR-00326 MATLAB closed by a pause
When the user pauses or cancels the execution, the app must close the MATLAB that it started in the background.

Note: This ends the case at once. The MATLAB that the user opened is another program, which the app never touches.

*Parent: HLFR-00101, HLFR-00103*

### LLFR-00336 Stages of the execution
The progress window must show one stage for the SISO matrices above one for the analyses.

*Parent: HLFR-00120*

### LLFR-00337 Stage of the SISO matrices
The stage of the SISO matrices must show a bar with the number of linear models already processed and the total number of linear models of the execution batch.

Note: A case with several managers counts its linear models once for each manager. All the linear models of a case count as processed when its SISO matrix is created or reused, or when the case fails. The owner decided this on 2026-12-27.

*Parent: HLFR-00120*

### LLFR-00338 Stage of the analyses
The stage of the analyses must show a bar with the number of linear models already analysed and the total number of linear models of the execution batch.

Note: The linear models are counted as in LLFR-00337. All those of a case count as analysed when the case is done or failed. The PNG files are created with the analyses.

*Parent: HLFR-00120*

### LLFR-00653 Place of the percentage
The percentage of the execution must be above the two stages of the progress window.

*Parent: HLFR-00208*

### LLFR-00654 Value of the percentage
The percentage of the execution must be the mean of those of the linear models processed in the two stages (LLFR-00337, LLFR-00338), rounded down to a whole number.

Note: For example, half of the linear models with their SISO matrix and none analysed is 25%.

*Parent: HLFR-00208*

### LLFR-00423 Color of the progress bars
The part of a progress bar that shows what is already done must be green.

*Parent: HLFR-00120, HLFR-00010*

### LLFR-00339 DELETED
DELETED

### LLFR-00398 Disabled cases in the progress window
The app must leave the disabled cases out of all the numbers of the progress window.

*Parent: HLFR-00120, HLFR-00132*

### LLFR-00340 Running case in the progress window
The progress window must show the name of the running case with the number of its linear models.

*Parent: HLFR-00120*

### LLFR-00341 Time of the execution
The progress window must show how long the execution has run, without the time during which it was paused.

*Parent: HLFR-00120*

### LLFR-00342 Buttons of the progress window
The progress window must have a pause button and a cancel button that do the same as those of the execute panel.

*Parent: HLFR-00120, HLFR-00101, HLFR-00103*

### LLFR-00498 Continue button of the progress window
The progress window must have a continue button, available only after a pause, that does the same as the play button of the execute panel.

*Parent: HLFR-00120, HLFR-00102*

### LLFR-00343 Progress window closed by the user
When the user closes the progress window, the app must go on with the execution.

*Parent: HLFR-00120*

### LLFR-00344 End of the progress window
The app must close the progress window when the execution ends or is cancelled.

*Parent: HLFR-00120*

### LLFR-00714 Width of the progress windows
The progress windows of the execution, of the documentation and of the full run must have a third of the width with which the main window opens.

*Parent: HLFR-00120, HLFR-00146, HLFR-00224*

### LLFR-00715 Line of the running case
The progress windows must show the name of the running case on a line of its own.

*Parent: HLFR-00120, HLFR-00146, HLFR-00224*

## SISO matrix

### LLFR-00304 SISO systems of the matrix
The app must ask the method `get_siso_models` for each SISO system that the analyses of the case use, without repeating one.

*Parent: HLFR-00112*

### LLFR-00305 Models of a case
The app must take the models of a case from its model folder, index file and envelope filter file as they are when its turn comes.

*Parent: HLFR-00112*

### LLFR-00306 Invalid SISO matrix
When the method `get_siso_models` fails or returns something other than a cell matrix with one row for each model and one column for each SISO system, besides their names, the case must fail.

*Parent: HLFR-00112, HLFR-00105*

### LLFR-00428 Names in the SISO matrix
When the first column or the first row of the matrix that `get_siso_models` returns has other names, or another order, than the linear models and the SISO systems that the app asked for, the case must fail.

*Parent: HLFR-00112, HLFR-00105*

### LLFR-00307 Case without models
When no model passes the filters of a case, the case must fail.

*Parent: HLFR-00112, HLFR-00105*

### LLFR-00308 Text of the name of the subfolder
The name of the subfolder of a case must have an underscore in place of each comma, with its space, of the line of the case.

Note: For example, `vs_analysis_model_manager_EnvFilter_new_FlapsLIB_pos15`. A number can follow it (LLFR-00309).

*Parent: HLFR-00216, HLFR-00113*

### LLFR-00309 Number of the subfolder
When the subfolder of a case would be one that holds the SISO matrix of another case, the app must add a number to its name.

*Parent: HLFR-00113*

### LLFR-00406 Format of the date
The date and the time at the end of the name of a file must have the format of `_Dec-27-2026_13h05`, before the extension.

Note: For example, `Siso_Matrix_vs_analysis_model_manager_EnvFilter_new_FlapsLIB_pos15_Dec-27-2026_13h05.mat`. The months are in English on every computer.

*Parent: HLFR-00134*

### LLFR-00407 One date for each run of a case
All the files that an execution creates for a case must have in their names the moment at which that case started.

Note: A SISO matrix that is reused keeps its own date.

*Parent: HLFR-00134*

### LLFR-00499 Second output of the manager
The app must take the information of HLFR-00153 from the second output of the method `get_siso_models`.

*Parent: HLFR-00153*

### LLFR-00500 Name of the information of the manager
The cell matrix with the information of the manager must have the name `manager_information` in the file, with the name of each piece in its first column and its value in the second.

*Parent: HLFR-00153*

### LLFR-00501 Manager without information
When the method `get_siso_models` has only one output, the information of the manager must hold only the name of the manager.

*Parent: HLFR-00153*

### LLFR-00502 Invalid information of the manager
When the second output of the method `get_siso_models` isn't a cell matrix with a text that isn't empty and a text or number in each row, the case must fail.

*Parent: HLFR-00153, HLFR-00105*

### LLFR-00503 Contents of the information
The managers of the repository must give the name, the version control, the link and the revision of their file and of their analysis model.

Note: They are in `models/nasa_gtm`. The version control is Git, SVN or none. The revision is that of the last change of the file, and says when the file has changes that aren't committed.

*Parent: HLFR-00153*

### LLFR-00310 One file for each manager
The execution must save one SISO matrix file for each analysis model manager of a case.

*Parent: HLFR-00114*

### LLFR-00311 Name of the SISO matrix
The cell matrix that the method returned must have the name `siso_matrix` in the file.

*Parent: HLFR-00114*

### LLFR-00312 DELETED
DELETED

### LLFR-00313 Name of the information
The cell matrix with the information of the case must have the name `information` in the file, with the name of each piece in its first column and its value in the second.

Note: The files and the folder are there with their full paths.

*Parent: HLFR-00115*

### LLFR-00790 Versions of the files of a case
The information of a case must also hold the version control, the link and the revision of its model folder, index file and envelope filter file.

Note: They are written as those of LLFR-00503. The version of the model folder is that of its linear models, so it is marked as modified when one of them isn't committed. When a version can't be known, for example without the program of Git or SVN, the information has none.

*Parent: HLFR-00115, HLFR-00154*

### LLFR-00791 Version of the linear models
The app must read the version of the model folder when it creates the SISO matrix.

Note: A reused SISO matrix keeps the version of the linear models that it was created with.

*Parent: HLFR-00115*

### LLFR-00795 Linear models without a saved version
When a reused SISO matrix has no version of its model folder, the app must read that version when the analyses run.

Note: For example, a SISO matrix saved before the versions were added. The app already asks about linear models that were written after the SISO matrix (HLFR-00214).

*Parent: HLFR-00154*

### LLFR-00794 Versions of the index and of the envelope filter
The versions of the index and of the envelope filter in the file of the partial KPI matrix must be those that the files have when the analyses run.

Note: The analyses read these two files again, also when they reuse a SISO matrix.

*Parent: HLFR-00154*

### LLFR-00327 Rest of the SISO matrix file name
After its prefix, the name of a SISO matrix file must have the name of its subfolder, followed by the name of the manager when the case has several.

*Parent: HLFR-00119*

### LLFR-00328 Files that are SISO matrices
The app must look for SISO matrices only in the `.mat` files whose names start with `Siso_Matrix_`.

*Parent: HLFR-00119, HLFR-00116*

### LLFR-00314 Reuse ticked
While the reuse tick box is ticked, the app must use a matching SISO matrix for each waiting case that has one at each of these moments: the tick, an add or an enabling of cases, a removal of an analysis, a change of the output folder, the opening of a session and the click on the play button.

*Parent: HLFR-00116*

### LLFR-00315 Reuse tick box
The tick box of the reuse must have the text "Reuse the saved SISO matrices", at the end of the block of the options.

*Parent: HLFR-00116*

### LLFR-00683 Tip of the reuse
The tip of the reuse tick box must list what a saved SISO matrix needs to be reused.

*Parent: HLFR-00116*

### LLFR-00316 Cases without a SISO matrix to reuse
When the user ticks the reuse box, the app must name in a message the waiting cases without a matching SISO matrix, except while no output folder is chosen.

*Parent: HLFR-00116*

### LLFR-00349 Reason without a match
The message of LLFR-00316 must say for each case that has a saved SISO matrix why it does not match.

Note: For example, it lacks linear models that pass now, or the trim values of some have changed.

*Parent: HLFR-00116*

### LLFR-00399 Disabled cases in the reuse message
The app must leave the disabled cases out of the message of LLFR-00316.

*Parent: HLFR-00116, HLFR-00132*

### LLFR-00350 Reused SISO matrices at the play
When the user clicks the play button while the reuse box is ticked, the app must check again the SISO matrices that the cases reuse.

*Parent: HLFR-00117*

### LLFR-00317 Reuse undone
When the user unticks the reuse box or changes the output folder, the app must take from the cases the SISO matrices that they reuse.

Note: While the box is ticked, the app then looks for matching SISO matrices again (LLFR-00314).

*Parent: HLFR-00116*

### LLFR-00345 Reuse in the session file
The session file must also hold whether the reuse box is ticked.

*Parent: HLFR-00004*

### LLFR-00346 Reuse at the start
The reuse box must be unticked at the start, in a new session and in an opened session file that doesn't hold it.

*Parent: HLFR-00116, HLFR-00003, HLFR-00005*

### LLFR-00347 DELETED
DELETED

### LLFR-00318 SISO matrix without a date
A SISO matrix whose file name has no date must count as older than those with one.

Note: The files saved before version 0.031 have no date. The app compares the other dates to the minute, and when they are equal takes the file with the information of the case, or else the one that was written last.

*Parent: HLFR-00135*

### LLFR-00319 DELETED
DELETED

### LLFR-00320 DELETED
DELETED

### LLFR-00321 DELETED
DELETED

### LLFR-00348 DELETED
DELETED

### LLFR-00322 DELETED
DELETED

### LLFR-00323 DELETED
DELETED

### LLFR-00324 DELETED
DELETED

### LLFR-00325 DELETED
DELETED

## Results of the analyses

### LLFR-00351 Numbers of the SISO systems
The SISO matrix file must also hold a cell matrix named `a_b_c_d_matrix`, with the A, B, C and D matrices of each SISO system in the place that the system has in `siso_matrix`.

Note: Python can't read the `ss` objects of MATLAB.

*Parent: HLFR-00114*

### LLFR-00352 SISO system that can't be analysed
When a SISO system of a case is discrete, has a delay or can't be written with the matrices of LLFR-00351, the case must fail.

*Parent: HLFR-00121, HLFR-00105*

### LLFR-00353 Saved SISO matrix without numbers
The app must reuse a saved SISO matrix only when its file has the matrix of LLFR-00351.

Note: The files saved before version 0.031 don't have it.

*Parent: HLFR-00117*

### LLFR-00662 Subfolders of the reuse
The app must look for the SISO matrix of a case only in the subfolders with the name of the case (LLFR-00308), also those with a number (LLFR-00309).

Note: The name has the envelope filter and the configuration, so a case with another envelope filter gets a new SISO matrix. The owner decided this on 2026-12-29.

*Parent: HLFR-00117*

### LLFR-00663 Linear models of the match
A saved SISO matrix must match a case only when it has every linear model that passes the filters of the case now.

Note: It can have others too (LLFR-00669). Two saved SISO matrices are never joined.

*Parent: HLFR-00117*

### LLFR-00664 Trim values of the match
A saved SISO matrix must match a case only when the linear models of LLFR-00663 have in its subindex the values that the index of the case has now.

Note: The variables that both have are compared. A case without an index file uses the index of LLFR-00419.

*Parent: HLFR-00117*

### LLFR-00665 SISO systems of the match
A saved SISO matrix must match a case only when it has every SISO system that the analyses of the case use.

Note: The analyses themselves can be others.

*Parent: HLFR-00117*

### LLFR-00666 Folder and manager of the match
A saved SISO matrix must match a case only when its model folder and its analysis model manager have the paths of those of the case.

*Parent: HLFR-00117*

### LLFR-00667 Saved SISO matrix without a subindex
The app must reuse a saved SISO matrix only when its file has the subindex of HLFR-00213.

Note: The files saved before version 0.033 don't have it.

*Parent: HLFR-00117, HLFR-00213*

### LLFR-00668 Values of the subindex of a SISO matrix
The subindex of a SISO matrix must have the values of the index file of its case or, without one, those of the index of LLFR-00419.

*Parent: HLFR-00213*

### LLFR-00354 Reused SISO matrix
A case that reuses a SISO matrix must wait for the execution of its analyses, with the check mark of the SISO matrix.

*Parent: HLFR-00116, HLFR-00099*

### LLFR-00672 One question about the versions
The app must ask the question of HLFR-00214 once for all the cases, after the click on the play button.

*Parent: HLFR-00214*

### LLFR-00673 Answers about the versions
The question of HLFR-00214 must have the buttons "Reuse", "Create again" and "Cancel".

*Parent: HLFR-00214*

### LLFR-00674 Contents of the question about the versions
The question of HLFR-00214 must name the cases with what may have changed in each one.

*Parent: HLFR-00214*

### LLFR-00675 SISO matrices created again
When the user chooses "Create again", the app must create new SISO matrices for all the cases of the question.

*Parent: HLFR-00214*

### LLFR-00676 Cancel of the question about the versions
When the user cancels the question of HLFR-00214, the app must leave everything as it was before the click on the play button.

*Parent: HLFR-00214*

### LLFR-00677 Versions after a pause
When the play button continues a paused execution, the app must keep the answers that the user gave in it about the same SISO matrices.

*Parent: HLFR-00214, HLFR-00102*

### LLFR-00678 Modified versions
When the saved or the current revision is marked as modified, the app must ask the question of HLFR-00214 whatever the dates of the files are.

Note: The owner decided this on 2026-12-29.

*Parent: HLFR-00214*

### LLFR-00679 Linear model written after the SISO matrix
The app must compare the time of the file of each linear model with the date in the name of the SISO matrix file.

Note: Without a date in the name, the time of the file of the SISO matrix is used.

*Parent: HLFR-00214*

### LLFR-00680 Rows of the current versions
The method `get_information` must return the rows of the second output of `get_siso_models` (LLFR-00499).

Note: The method is optional. Without it, the app can not compare the versions, so it asks.

*Parent: HLFR-00215*

### LLFR-00681 Managers with the current versions
The managers of the repository must have the method `get_information`.

*Parent: HLFR-00215*

### LLFR-00682 Text while the versions are read
While the app reads the current versions, the progress window must say so.

*Parent: HLFR-00215, HLFR-00120*

### LLFR-00355 One class for each analysis
Each analysis must have a class of its own, with one method that gets its response, one named `extract_kpis` that gives its KPIs and one named `plot` that makes its plot.

*Parent: HLFR-00121*

### LLFR-00356 Names of the methods that get a response
The method of an analysis that gets its response must have the name of the kind of response: `get_frequency_response`, `get_time_response` or `get_poles_and_zeros`.

*Parent: HLFR-00121*

### LLFR-00357 Analyses of each SISO system
The analysis manager must run on each SISO system only the analyses that the case has for it.

*Parent: HLFR-00121*

### LLFR-00669 Other linear models of a reused matrix
The app must leave the linear models of a reused SISO matrix that don't pass the filters now out of the plots, the KPIs and the analysis data.

*Parent: HLFR-00121*

### LLFR-00670 Linear model missing from a SISO matrix
When the SISO matrix of a case lacks a linear model that passes its filters when its analyses run, the case must fail.

Note: For example, when the user changes the envelope filter during a pause.

*Parent: HLFR-00121, HLFR-00105*

### LLFR-00358 Folder of the results
The execution must save the results of the analyses in the folder of the SISO matrix that they come from.

*Parent: HLFR-00122, HLFR-00113*

### LLFR-00359 Name of the partial KPI matrix file
The name of the file of a partial KPI matrix must be `PartialKPIMatrix_` followed by what the name of its SISO matrix file has between `Siso_Matrix_` and the date, and by the date of LLFR-00407.

*Parent: HLFR-00122*

### LLFR-00429 Results of cases with the same SISO matrix
When another case of the same execution already has the name of a file of results, whatever its date is, the app must add a number before the date in the new name.

Note: For example, two cases with different analyses that reuse the same SISO matrix.

*Parent: HLFR-00122, HLFR-00129*

### LLFR-00360 Name of the partial KPI matrix
The partial KPI matrix must have the name `partial_kpi_matrix` in its file.

*Parent: HLFR-00122*

### LLFR-00361 Titles of the columns of KPIs
The titles of the first row of the partial KPI matrix must join the names of the SISO system and of the analysis with an underscore, with underscores in place of the spaces and hyphens of the analysis.

Note: For example, `BL_at_vs_sensor_Nichols` and `vs_cmd_to_vs_fts_Step_input`.

*Parent: HLFR-00123*

### LLFR-00362 Cell of KPIs
Each cell with KPIs must hold a cell matrix with the name of each KPI, with its unit, in the first column and its value in the second.

*Parent: HLFR-00123*

### LLFR-00363 Analyses without KPIs
The cells of the analyses without KPIs must hold the text `no KPIs`.

Note: Only the ramp input has none.

*Parent: HLFR-00123*

### LLFR-00416 Ranges of the subindex
The file of the partial KPI matrix must also hold a cell matrix named `subindex_ranges`, in the format of the `ranges` matrix (LLFR-00154), with the minimum and the maximum of each variable among the linear models of the subindex.

*Parent: HLFR-00138*

### LLFR-00417 Rows of the subindex
The rows of the subindex must follow the order of the rows of the partial KPI matrix.

*Parent: HLFR-00138*

### LLFR-00418 Linear model without values
The subindex must hold `NaN` as the values of a linear model that the index doesn't have.

Note: For example, a model without a complete `y_trim` in a case without an index file. The ranges leave these values out.

*Parent: HLFR-00138*

### LLFR-00419 Subindex without an index file
When a case has no index file, the app must take its subindex from an index that it creates from the model folder of the case.

Note: This index follows the rules of the index creation (HLFR-00013 to HLFR-00015), and no file is written for it. The owner decided this on 2026-12-27.

*Parent: HLFR-00138*

### LLFR-00420 Variables of the created index
The index of LLFR-00419 must have the variables of the first linear model of the folder, in alphabetical order, that has a `y_trim`.

*Parent: HLFR-00138*

### LLFR-00421 One created index for each folder
An execution must create the index of LLFR-00419 only once for all the cases with the same model folder.

*Parent: HLFR-00138*

### LLFR-00422 Index file that can't be read
When the index file of a case can't be read for the subindex, the case must fail.

*Parent: HLFR-00138, HLFR-00105*

### LLFR-00450 SISO matrix of a partial KPI matrix
The information in the file of the partial KPI matrix must also have the name of its SISO matrix file.

Note: The cell matrices are `information` and `manager_information`, as in the SISO matrix file.

*Parent: HLFR-00154*

### LLFR-00364 Lowest margin
The lowest margin must be the one with the smallest absolute value among all the crossings of the curve, with its sign.

Note: A negative gain margin is a decrease of the gain, and a negative phase margin is a lead. A curve that starts on the negative real axis crosses it at 0 rad/s.

*Parent: HLFR-00124*

### LLFR-00365 Margin without a crossing
A margin that the curve never reaches must be `Inf`, with `NaN` as its frequency.

*Parent: HLFR-00124*

### LLFR-00366 Curve that crosses a diamond
A curve must count as crossing a diamond when one of its points is strictly inside the diamond around -180 deg or around any other phase that differs from it by a multiple of 360 deg.

*Parent: HLFR-00124, HLFR-00238*

### LLFR-00746 Texts of the diamond crossing
The diamond crossing must be one of the texts `none`, `acceptable diamond` and `unacceptable diamond`, except as in LLFR-00747.

*Parent: HLFR-00238*

### LLFR-00747 Diamond crossing without criteria
When the gain or the phase margin has no criteria, the diamond crossing must use the safe margins diamond (HLFR-00126), with the text `none` or `6 dB, 45 deg diamond`.

Note: The Nichols plot then shows the same diamond (LLFR-00377).

*Parent: HLFR-00238, HLFR-00126*

### LLFR-00748 Diamond crossing without a color
The app must leave the diamond crossing of LLFR-00747 without a result.

Note: It has then no color, and doesn't count for the other colors.

*Parent: HLFR-00239, HLFR-00240*

### LLFR-00749 Diamonds in the partial KPI matrix
The file of a partial KPI matrix must also hold a cell matrix named `diamond_criteria`, with the title of each column of KPIs whose margins have criteria and the margins of its two diamonds.

Note: The documentation then knows which diamonds the execution used, also when the criteria changed later. The criteria of the documentation panel only tell whether the diamond crossing has a color.

*Parent: HLFR-00238, HLFR-00239*

### LLFR-00796 Name of the matrix of the used criteria
The criteria of HLFR-00255 must be in a cell matrix named `criteria`, in the format of LLFR-00603, with only those of the analyses of the case.

*Parent: HLFR-00255*

### LLFR-00367 Overshoot
The overshoot must be how much the highest value of the response exceeds the step input, in percent of the step input.

Note: The step input is 1. A response that never exceeds it has 0. The owner decided this on 2026-12-29.

*Parent: HLFR-00125*

### LLFR-00368 Rise time
The rise time must be the time that the response takes from 10% to 90% of its final value.

Note: The app calculates the KPIs of the step with more points than the analysis data has, because a slow mode makes the response long and would hide a fast one.

*Parent: HLFR-00125*

### LLFR-00617 Undershoot
The undershoot must be how much the highest value of the response stays below the step input, in percent of the step input.

Note: A response that reaches the step input has 0, so a response never has both an overshoot and an undershoot. The owner decided this on 2026-12-29. MATLAB calls undershoot something else: how far the response goes to the wrong side of zero.

*Parent: HLFR-00125*

### LLFR-00369 Time to double
The time to double must be the natural logarithm of 2 divided by the positive real part of the pole.

*Parent: HLFR-00180*

### LLFR-00370 Step KPI that doesn't exist
A KPI of the step input that doesn't exist must be `NaN`.

Note: For example, the overshoot, the undershoot and the rise time of a response without a final value, and the rise time of one whose final value is zero.

*Parent: HLFR-00125*

### LLFR-00547 Custom analyses of a running case
The execution must use the frequency range that the file of a custom analysis has when the case runs.

*Parent: HLFR-00121, HLFR-00171*

### LLFR-00548 Case with a missing custom analysis
When the file of a custom analysis lacks it or can't be used, the case must fail.

*Parent: HLFR-00121, HLFR-00105*

### LLFR-00551 Frequencies of a custom Bode
The frequency response of a custom Bode analysis must have its first and last points at the limits of its frequency range.

Note: Without one of the limits, that end is the one of the original analysis.

*Parent: HLFR-00178, HLFR-00179*

### LLFR-00572 Margins outside the range
The margins of a custom Bode analysis must come only from the crossings inside its frequency range.

Note: Without a crossing there, they are those of LLFR-00365. The KPI of the diamond also considers only this part of the curve.

*Parent: HLFR-00179*

### LLFR-00552 Frequency of a pole
The frequency of a pole or zero must be its distance from the origin.

Note: It is the natural frequency, as in MATLAB. A pole or zero at a limit of the range is inside it.

*Parent: HLFR-00178, HLFR-00179, HLFR-00180*

### LLFR-00557 Empty map
When a map has no pole or zero in its frequency range, the plot must say so.

*Parent: HLFR-00178*

### LLFR-00658 Axes of a map with a largest frequency
The axes of a map with a largest frequency must reach it on the left, at the top and at the bottom.

Note: The range is in rad/s and the axes are in seconds⁻¹, which are the same numbers. The right side only grows for unstable poles and zeros.

*Parent: HLFR-00178*

### LLFR-00659 Axes of a map without a largest frequency
The axes of a map without a largest frequency must fit its poles and zeros.

*Parent: HLFR-00178, HLFR-00127*

### LLFR-00550 DELETED
DELETED

### LLFR-00553 Lowest damping
The pole of the KPIs must be the one with the lowest damping among those away from the origin.

Note: A pole at the origin has no damping. The damping of an unstable pole is negative.

*Parent: HLFR-00180*

### LLFR-00575 Poles with the same damping
When several poles share the lowest damping, the pole of the KPIs must be the slowest one or, when they are unstable, the fastest one.

*Parent: HLFR-00180*

### LLFR-00618 Size of a margin
The app must compare a margin with its criteria without its sign.

Note: A margin of -8 dB is as good as one of 8 dB. The owner decided this on 2026-12-29.

*Parent: HLFR-00202*

### LLFR-00619 Closed loop of a broken loop
The app must take as unstable a broken loop SISO system whose closed loop, with a negative feedback of 1, has a pole with a positive real part.

Note: This is the closed loop of the critical point of the Nichols plot. All its poles count, also for a custom analysis with a frequency range.

*Parent: HLFR-00201*

### LLFR-00620 Value equal to a limit
A KPI equal to its satisfactory or its unacceptable value must have the better of the two results that this value separates.

Note: For example, with 6 and 3, a margin of 6 dB is satisfactory and one of 3 dB is acceptable.

*Parent: HLFR-00193*

### LLFR-00621 Order of the curves
The plots must draw the red curves over the yellow ones, and these over the green ones.

*Parent: HLFR-00195*

### LLFR-00637 Yellow of the plots
The yellow of the plots must be darker than that of the summary tables, so that it is seen on white.

*Parent: HLFR-00194*

### LLFR-00622 Blue of the curves
The blue of the curves without criteria must be the first color of the curves of MATLAB.

*Parent: HLFR-00232*

### LLFR-00641 Analysis with all its criteria skipped
The app must treat an analysis whose criteria are all skipped as one without criteria (HLFR-00232, LLFR-00632).

Note: An unstable closed loop only makes red the margins that are not skipped (HLFR-00201).

*Parent: HLFR-00204*

### LLFR-00642 Skipped criteria in the introduction
The introduction must say which criteria are skipped.

*Parent: HLFR-00200, HLFR-00204*

### LLFR-00623 Criteria of the PNG files
The PNG files of a case must have the colors of the criteria that the file chosen in the analysis panel has when the case runs.

*Parent: HLFR-00195*

### LLFR-00624 Criteria that can't be used
When the file of LLFR-00623 can't be used, the case must fail.

Note: Also without the option of the PNG files, because the diamond crossing uses the criteria (HLFR-00238).

*Parent: HLFR-00195, HLFR-00238, HLFR-00105*

### LLFR-00554 Names of the pole KPIs
The names of the pole KPIs must be `pole position`, `lowest damping`, `lowest damping frequency (rad/s)` and `lowest damping time to double (s)`, in this order.

*Parent: HLFR-00180*

### LLFR-00555 Text of the pole position
The position of a pole must be a text such as `-3 + 5j`, with the positive imaginary part of a pair.

Note: A real pole has only its real part.

*Parent: HLFR-00180*

### LLFR-00556 Pole KPI that does not exist
A pole KPI that doesn't exist must be `NaN`.

Note: For example, the time to double of a stable pole, and the four KPIs of a range without poles.

*Parent: HLFR-00180*

### LLFR-00558 Custom analyses in the partial KPI matrix
The file of a partial KPI matrix with custom analyses must also hold a cell matrix named `custom_analyses`, with the column, the SISO system, the name, the original analysis and the frequency range of each one.

Note: The documents and the summary tables then know the custom analyses, also when the custom analysis and criteria file changed later.

*Parent: HLFR-00122, HLFR-00174*

### LLFR-00371 Analysis data file
The execution must save the time and frequency responses of each SISO matrix in a `.mat` file whose name is `AnalysisData_` followed by what the name of its SISO matrix file has between `Siso_Matrix_` and the date, and by the date of LLFR-00407.

Note: pitangas_plot opens it. The owner asked for it on 2026-12-27.

*Parent: HLFR-00129*

### LLFR-00372 Signals of the analysis data file
Each vector of the analysis data file must be a variable whose name joins with underscores the names of the linear model, of the SISO system, of the analysis and of the vector: `frequency`, `gain` and `phase`, or `time` and `value`.

Note: Each character that isn't a letter, a digit or an underscore becomes an underscore. The names are long, because those of the linear models are.

*Parent: HLFR-00129*

### LLFR-00373 Length of the signals
All the vectors of an analysis data file must have the same number of samples.

Note: pitangas_plot refuses a file with signals of different lengths.

*Parent: HLFR-00129*

### LLFR-00374 Name of a PNG file
The name of the PNG file of a plot must be the title of its column of KPIs (LLFR-00361), followed by the name of the manager when the case has several, and by the date of LLFR-00407.

*Parent: HLFR-00128*

### LLFR-00375 Parts of the Bode plot
The Bode plot must show the gain in dB above the phase in degrees, over a logarithmic axis of the frequency in rad/s.

*Parent: HLFR-00127*

### LLFR-00797 Place of the criteria in a plot
The PNG file of a plot must show the values of HLFR-00254 in one line centered above the plot, separated by a comma between the KPIs.

*Parent: HLFR-00254*

### LLFR-00811 Names of a plot
The image of a plot must leave out the names of its analysis and of its SISO system.

Note: They are in the title of the plot on the page of the document (LLFR-00458) and in the name of the PNG file (LLFR-00374). The owner decided this on 2026-12-30.

*Parent: HLFR-00128, HLFR-00149*

### LLFR-00814 Name of the damping above a map
The line of LLFR-00797 must name the lowest damping of the maps "damping".

Note: The colors behind the map are those of any damping, not only of the lowest one. The KPI keeps its name everywhere else. The owner asked for this on 2026-12-30.

*Parent: HLFR-00254*

### LLFR-00812 Long line of criteria
When the line of LLFR-00797 is wider than the plot, the PNG file must show the line with smaller letters.

*Parent: HLFR-00254*

### LLFR-00798 Backgrounds of the criteria in a plot
Each value of HLFR-00254 must have the light green, yellow or red background of its result.

*Parent: HLFR-00254*

### LLFR-00799 Skipped criteria above a plot
The line of LLFR-00797 must leave out the skipped criteria.

Note: A plot without criteria has no such line.

*Parent: HLFR-00254, HLFR-00204*

### LLFR-00884 Text of the frequency range above a plot
The specification of HLFR-00268 must be the frequency range of the custom analysis, without the limits that the user left at 0 or `Inf`.

Note: For example, `0.01 to 30 rad/s`, `≥ 1 rad/s` or `≤ 10 rad/s`. The frequency range is all that the user can specify today. The suffix is in the title of the plot. Without a limit there is no text.

*Parent: HLFR-00268*

### LLFR-00885 Place of the specification above a plot
The specification of HLFR-00268 must be in a line of its own, centered between the line of LLFR-00797 and the plot.

Note: It is there also when the plot has no criteria.

*Parent: HLFR-00268*

### LLFR-00886 Text of the unstable closed loop above a plot
The line of LLFR-00797 of a Bode or Nichols plot must end with the text "unstable" on the light red background, after a comma.

Note: It is there whether a linear model is unstable or not. The owner decided this on 2026-12-31.

*Parent: HLFR-00269*

### LLFR-00887 Unstable closed loop without criteria
The text of LLFR-00886 must appear only while a margin of the plot has criteria that aren't skipped.

Note: Without them, an unstable closed loop has no color (LLFR-00641).

*Parent: HLFR-00269*

### LLFR-00376 Limits of the Nichols plot
The Nichols plot must show the gains from -40 dB to 40 dB.

Note: They are the limits of `example_vs_analysis.m`, in which the critical point can be seen well.

*Parent: HLFR-00127*

### LLFR-00377 Diamond of the Nichols plot
When the gain or the phase margin has no criteria, the Nichols plot must show the safe margins diamond (HLFR-00126) in place of the two diamonds of HLFR-00233.

Note: The background is then white. Skipped criteria count as none (LLFR-00641).

*Parent: HLFR-00126, HLFR-00127, HLFR-00233, HLFR-00237*

### LLFR-00737 Corners of the diamonds
The corners of each diamond of HLFR-00233 must be at its gain margin above and below the critical point and at its phase margin to each side of it.

Note: The margins are measured only on the two axes of the critical point. A curve that crosses a side of a diamond between them has the color of the diamond crossing (HLFR-00240).

*Parent: HLFR-00233*

### LLFR-00738 Curve that leaves the Nichols plot
A curve that leaves the Nichols plot at one side must go on at the other side.

*Parent: HLFR-00234*

### LLFR-00378 Grid of the Nichols plot
The Nichols plot must show the lines of constant gain and constant phase of the closed loop.

*Parent: HLFR-00127*

### LLFR-00379 Marks of the maps
The maps must show each pole as a cross and, on the pole-zero map, each zero as a circle.

*Parent: HLFR-00127*

### LLFR-00380 Grid of the maps
The maps must show the lines of constant damping and of constant natural frequency.

*Parent: HLFR-00127*

### LLFR-00739 Unstable side of the maps
The background of the maps must have on the unstable side the color of a negative damping.

*Parent: HLFR-00235*

### LLFR-00740 Limits of the background of the maps
The maps must show the limits of a painted frequency range as grey circles.

Note: Without a largest frequency, the background goes to the borders of the plot.

*Parent: HLFR-00235*

### LLFR-00741 Sides of the background of the step input
The background of the step input plot must follow the criteria of the overshoot above the step input and those of the undershoot below it.

Note: The undershoot is measured from the highest value of the response (LLFR-00617), so a curve that goes down after its highest value can cross a worse region than its result.

*Parent: HLFR-00236*

### LLFR-00742 Background without criteria
The background must stay white where its KPI has no criteria.

Note: For example, below the step input when the criteria of the undershoot are skipped.

*Parent: HLFR-00235, HLFR-00236*

### LLFR-00743 Height of the step input plot
The step input plot must also show the start of the region of the unacceptable overshoot, up to an amplitude of 1.5.

Note: A higher limit would make the curves too small.

*Parent: HLFR-00236*

### LLFR-00381 Input of the ramp plot
The plot of the ramp input must show the input as a grey line.

*Parent: HLFR-00127*

### LLFR-00382 Removed analysis
When an opened session file or analysis set file has a handling qualities analysis, the app must open the file without that analysis.

*Parent: HLFR-00005, HLFR-00088*

### LLFR-00383 Message about a removed analysis
When the app opens a file without its handling qualities analyses, it must say so in a message.

*Parent: HLFR-00005, HLFR-00088*

### LLFR-00384 Types of the SISO systems in the file
The SISO matrix file must also hold a cell matrix named `siso_types`, with the name of each SISO system in its first column and its type, `broken loop` or `command`, in its second.

Note: The type tells which analyses a SISO system can have, also when the matrix is reused.

*Parent: HLFR-00114, HLFR-00124*

### LLFR-00385 SISO matrices of an earlier version
The message of LLFR-00316 must say for which cases the only saved SISO matrix lacks the numbers of LLFR-00351 or the subindex of HLFR-00213.

*Parent: HLFR-00116*

### LLFR-00386 SISO system missing from a reused matrix
When a reused SISO matrix lacks a SISO system of the case, the case must fail.

Note: For example, a file that changed after the click on the play button.

*Parent: HLFR-00121, HLFR-00105*

### LLFR-00387 Analyses that a type doesn't have
When the app has read a manager, it must remove from the analysis set and from the cases the analyses that aren't available for the type of their SISO system.

Note: For example, the Bode and Nichols analyses of a command SISO system in a session file saved before they were removed.

*Parent: HLFR-00080, HLFR-00081*

### LLFR-00388 Message about the analyses of a type
When the app removes analyses that a type doesn't have (LLFR-00387), it must name them in a message.

*Parent: HLFR-00080, HLFR-00081*

## Execute panel in the session

### LLFR-00272 Execute panel in the session file
The session file must also hold the path of the output folder, the ticks of the options and the cases.

*Parent: HLFR-00004*

### LLFR-00400 Disabled cases in the session file
The session file must also hold which cases are disabled.

*Parent: HLFR-00004*

### LLFR-00273 Execute panel restored
When the user opens a session file, the app must replace the output folder, the options and the cases with those of the file.

*Parent: HLFR-00005*

### LLFR-00274 New session clears the execute panel
When the user clicks "New session", the app must clear the output folder, the options and the cases.

*Parent: HLFR-00003*

### LLFR-00275 Unsaved execute choices
When the output folder, the options or the cases differ from those of the last saved or opened session, or from the empty initial state when there is none, the app must ask for confirmation before it starts a new session or opens a session.

*Parent: HLFR-00006*

### LLFR-00276 Session file without the execute panel
When an opened session file holds no output folder, options or cases, the app must clear them.

Note: For example, a session file saved before the execute panel was built.

*Parent: HLFR-00005*

### LLFR-00391 Options of an earlier version
When an opened session file has the options of an earlier version for the SISO matrix, the PDF document or the Word document, the app must open the file without them.

*Parent: HLFR-00005*

## Documentation panel

### LLFR-00392 Title of the documentation panel
The documentation panel must show the title "Documentation" at its top.

*Parent: HLFR-00001*

### LLFR-00393 DELETED
DELETED

### LLFR-00430 Lines between the documentation blocks
The documentation panel must separate its blocks with thin lines.

*Parent: HLFR-00139*

### LLFR-00431 Icon of the results folder
The button that chooses the results folder must show only the icon of an open folder, with its name in a tip.

*Parent: HLFR-00140*

### LLFR-00432 Text without a results folder
While no results folder is chosen, the documentation panel must show in place of its name a text that says that it is missing.

*Parent: HLFR-00140*

### LLFR-00433 Results folder name without its path
The documentation panel must show the name of the results folder without the path that leads to it.

*Parent: HLFR-00140*

### LLFR-00625 Icon of the criteria choice
The button of the documentation panel that chooses the custom analysis and criteria file must show only the icon of an arrow over a curve, with its name in a tip.

*Parent: HLFR-00196*

### LLFR-00626 Criteria choice removed
The documentation panel must have a button that removes the choice of the custom analysis and criteria file.

*Parent: HLFR-00196*

### LLFR-00627 Invalid criteria choice
When the file that the user chooses in the documentation panel isn't a custom analysis and criteria file (LLFR-00541), the app must refuse it with a message that says why.

*Parent: HLFR-00196, HLFR-00067*

### LLFR-00628 Text without criteria
While no custom analysis and criteria file is chosen, the documentation panel must show in place of its name a text that says so.

*Parent: HLFR-00196*

### LLFR-00629 Click on the criteria
A click on the name of the custom analysis and criteria file of the documentation panel must open it in the custom analysis and criteria definition window.

*Parent: HLFR-00196*

### LLFR-00434 Format at the start
PDF must be the only ticked format at the start, in a new session and in an opened session file that doesn't hold the formats.

*Parent: HLFR-00141, HLFR-00003, HLFR-00005*

### LLFR-00435 Choice of the formats
The formats must be two tick boxes on one line, "PDF" and "Word".

*Parent: HLFR-00141*

### LLFR-00816 Session file with only one format
When an opened session file of an earlier version holds one format, the app must tick only that format.

Note: Before version 0.037, the user could only choose one of the two.

*Parent: HLFR-00141, HLFR-00005*

### LLFR-00817 Generation without a format
While no format is ticked, the generation must create only the summary tables.

Note: The PNG files of the analyses are then not needed. Those of the envelope images are used (HLFR-00265).

*Parent: HLFR-00141, HLFR-00148*

### LLFR-00436 Summary table tick box
The tick box of the summary tables must have the text "Create the summary tables", below the choice of the format.

*Parent: HLFR-00142*

### LLFR-00437 Summary tables at the start
The tick box of the summary tables must start ticked, also in a new session.

*Parent: HLFR-00142*

### LLFR-00438 Icons of the summary table choices
The buttons that choose the sub-filter and the definition must show only the icons of a funnel and of the columns of a table, with their names in tips.

*Parent: HLFR-00143, HLFR-00163*

### LLFR-00439 Sub-filter and definition removed
The sub-filter and the definition must each have a button that removes the choice.

Note: Both are optional. Without a sub-filter every linear model passes, and without a definition the tables have no flight condition variables.

*Parent: HLFR-00143, HLFR-00163*

### LLFR-00440 Invalid sub-filter
When the file that the user chooses as the sub-filter isn't an envelope filter (LLFR-00116), the app must refuse it with a message that says why.

*Parent: HLFR-00143, HLFR-00067*

### LLFR-00441 Files offered as a definition
The dialogs that open a summary table definition must offer only the `.mat` files whose names start with `SummaryTableDefinition_`.

*Parent: HLFR-00163, HLFR-00160*

### LLFR-00442 Click on a definition
A click on the name of the chosen definition must open it in the summary table definition window.

*Parent: HLFR-00163*

### LLFR-00443 Documentation panel in the session file
The session file must also hold the results folder, the format, the tick of the summary tables, the sub-filter, the definition and the custom analysis and criteria file.

*Parent: HLFR-00004*

### LLFR-00444 Documentation panel restored
When the user opens a session file, the app must replace the choices of the documentation panel with those of the file.

*Parent: HLFR-00005*

### LLFR-00445 New session clears the documentation panel
When the user clicks "New session", the app must clear every choice of the documentation panel.

*Parent: HLFR-00003*

### LLFR-00446 Unsaved documentation choices
When the choices of the documentation panel differ from those of the last saved or opened session, or from the empty initial state when there is none, the app must ask for confirmation before it starts a new session or opens a session.

*Parent: HLFR-00006*

### LLFR-00447 Session file without the documentation panel
When an opened session file holds no choices of the documentation panel, the app must clear them.

*Parent: HLFR-00005*

## Generation of the documentation

### LLFR-00469 Place of the generation buttons
The documentation panel must show the play and cancel buttons as icons on the line of the title of the generation block.

*Parent: HLFR-00145*

### LLFR-00470 What the generation needs
The generation must be unable to start while no results folder is chosen, neither a format nor the summary tables are ticked, or the execution runs.

*Parent: HLFR-00145*

### LLFR-00471 Generation that can't start
When the user clicks the play button of the documentation while the generation can't start (LLFR-00470), the app must say why.

*Parent: HLFR-00145, HLFR-00067*

### LLFR-00472 DELETED
DELETED

### LLFR-00473 DELETED
DELETED

### LLFR-00474 Cancel of the generation
When the user cancels the generation, the app must stop it without creating a file.

Note: The files are only written once all the cases are ready.

*Parent: HLFR-00145*

### LLFR-00475 Folder without results
When the chosen folder has no results, the app must say so in a message.

*Parent: HLFR-00145, HLFR-00067*

### LLFR-00478 Choices during the generation
While the generation runs, the app must keep the choices of the documentation panel from being changed.

*Parent: HLFR-00145*

### LLFR-00479 Execution during the generation
While the generation runs, the execution must be unable to start.

Note: The execution could clear the files that the generation reads.

*Parent: HLFR-00145, HLFR-00104*

### LLFR-00482 Closing during the generation
When the user closes the app during the generation, the app must ask for confirmation before it cancels the generation.

*Parent: HLFR-00145*

### LLFR-00483 End of the generation
When the generation ends, the documentation panel must show the names of the files that it created.

*Parent: HLFR-00145*

### LLFR-00656 Program of a created document
The app must open a created file with the program that the operating system uses for its type.

*Parent: HLFR-00210*

### LLFR-00657 Created document that cannot be opened
When a created file can't be opened, the app must say so in a message with its path.

*Parent: HLFR-00210, HLFR-00067*

### LLFR-00660 Option that opens the folder
The option of HLFR-00211 must have the text "Open the folder".

*Parent: HLFR-00211*

### LLFR-00480 Bar of the generation
The progress window of the documentation must show a bar with the number of cases already documented and their total number.

*Parent: HLFR-00146*

### LLFR-00481 Running case of the generation
The progress window of the documentation must show the name of the running case.

*Parent: HLFR-00146*

### LLFR-00506 Generation window closed by the user
When the user closes the progress window of the documentation, the app must go on with the generation.

*Parent: HLFR-00146*

### LLFR-00507 End of the generation window
The app must close the progress window of the documentation when the generation ends or is cancelled.

*Parent: HLFR-00146*

### LLFR-00508 Cancel button of the generation window
The cancel button of the progress window of the documentation must do the same as that of the documentation panel.

*Parent: HLFR-00147*

### LLFR-00448 Results of a folder
The generation must take the cases from the partial KPI matrix files that are in the results folder and in its subfolders of every depth.

*Parent: HLFR-00140, HLFR-00148*

### LLFR-00449 Most recent results of a case
When a folder has several partial KPI matrix files whose names differ only in their dates, the generation must use only the most recent one.

*Parent: HLFR-00149*

### LLFR-00517 Cases of the same name
When cases of different subfolders have the same name, the documentation must show the path of its subfolder before the name of each one.

Note: For example, `run_2/EnvFilter_new_FlapsLIB_pos15`. The path starts at the results folder and leaves out the subfolder that has the name of the case. A tab of a summary table may have no room for it (LLFR-00462); the tabs follow the order of the sections of the document.

*Parent: HLFR-00149, HLFR-00152*

### LLFR-00451 Partial KPI matrix without its SISO matrix
When the file of a partial KPI matrix doesn't have the name of LLFR-00450, the generation must use the most recent SISO matrix file of the same name that isn't newer than it.

Note: The files saved by version 0.031 don't have it.

*Parent: HLFR-00149*

### LLFR-00452 Manager of a case
The generation must tell the managers apart by the path of their files.

*Parent: HLFR-00148, HLFR-00152*

### LLFR-00453 Name of a document
The name of a document must be `Documentation_` followed by the name of its manager and by the date of LLFR-00406.

*Parent: HLFR-00148*

### LLFR-00454 Name of a summary table file
The name of a summary table file must be `SummaryTable_` followed by the name of its manager and by the date of LLFR-00406.

*Parent: HLFR-00152*

### LLFR-00455 Managers of the same name
When two managers of different folders have the same name, the app must add a number before the date in the names of the files of the second one.

*Parent: HLFR-00148, HLFR-00152*

### LLFR-00533 Files of the documentation that already exist
When a file that the generation would create for a manager already exists, the app must add a number before the date in the names of the files of that manager.

Note: For example, a second generation in the same minute.

*Parent: HLFR-00148, HLFR-00152*

### LLFR-00456 Folder of the documentation
The app must save the documents and the summary tables in the results folder.

*Parent: HLFR-00148, HLFR-00152*

### LLFR-00509 Types of the files
The documents must be `.pdf` or `.docx` files, and the summary tables `.xlsx` files.

*Parent: HLFR-00148, HLFR-00152*

### LLFR-00457 Pages of a document
A document must show each plot of an analysis on a page of its own.

*Parent: HLFR-00149*

### LLFR-00744 Shape of the plots
The PNG file of a plot must be 1.54 times as wide as it is high.

Note: With 90% of the width of the page, the plot then fills the height that the titles and the footer leave.

*Parent: HLFR-00231*

### LLFR-00745 PNG files with another shape
A document must show a PNG file with another shape without deforming it, in the space of the other plots.

Note: For example, those created before this version, which are narrower.

*Parent: HLFR-00231*

### LLFR-00752 Space around the plots
A plot in a document must leave an empty space of at least 8 points below its title and above the footer.

*Parent: HLFR-00231*

### LLFR-00818 Footer of the documents
Each page of a document must have in its footer the title of the document at the left and the number of the page at the right.

Note: The owner asked for the same footer in both formats on 2026-12-30.

*Parent: HLFR-00256*

### LLFR-00819 Fonts of the PDF documents
A PDF document must use the fonts of the Word document, Calibri and Cambria, except as in LLFR-00820.

*Parent: HLFR-00256*

### LLFR-00820 Computer without the fonts of Word
When the computer lacks the fonts of LLFR-00819 or they lack a character of the document, the PDF must use the font DejaVu Sans.

Note: The fonts come with Word and with Windows.

*Parent: HLFR-00256*

### LLFR-00771 Long titles above a plot
Each title above a plot in a document must fit in one line, with smaller letters when it is long.

Note: A second line would move the plot to the next page. The navigation panel has the same text.

*Parent: HLFR-00149, HLFR-00231*

### LLFR-00458 Titles in a document
The title of a section must be the names of HLFR-00241 joined with an underscore, and that of a plot the names of its SISO system and of its analysis, except as in LLFR-00750 and LLFR-00751.

Note: For example, `EnvFilter_new_FlapsLIB_pos15`. The manager is in the name of the file and in the introduction. The number of a subfolder (LLFR-00309) stays. The messages have the whole name of the case.

*Parent: HLFR-00149, HLFR-00241*

### LLFR-00750 Section without an envelope filter
The section and the tab of a case without an envelope filter must have the name of its index file or, without one, of its model folder.

*Parent: HLFR-00241*

### LLFR-00751 Sections of the same name
When two cases of one manager would have the same section title, the second one must have the whole name of the case.

Note: For example, results of a case with several managers (LLFR-00684) beside those of a case with one of them.

*Parent: HLFR-00241*

### LLFR-00686 Names of the PNG files in the results
The file of a partial KPI matrix must also hold a cell matrix named `png_files`, with the title of each column of KPIs and the name of its PNG file.

Note: It has only its titles without the option of the PNG files. In a file saved before this matrix was added, the app finds the PNG files by their names (LLFR-00374) and the date of the partial KPI matrix.

*Parent: HLFR-00217*

### LLFR-00841 Envelope image that can't be drawn in a case
While the option of the PNG files is ticked, a case must fail when one of its envelope images can't be drawn with its points.

Note: For example, when a variable of its axes isn't chosen or isn't in the index. The owner decided this on 2026-12-30.

*Parent: HLFR-00264, HLFR-00105*

### LLFR-00842 Names of the envelope image files
The name of the PNG file of an envelope image must be `Envelope_image_` followed by its number, by the name of the manager when the case has several, and by the date of LLFR-00407.

*Parent: HLFR-00264, HLFR-00134*

### LLFR-00843 Envelope images in the results
The file of a partial KPI matrix must also hold a cell matrix named `envelope_image_files`, with the name of the PNG file of each envelope image and the text of LLFR-00846.

Note: It has only its titles without images or without the option of the PNG files. The results saved before this matrix was added have no envelope images in their documents.

*Parent: HLFR-00263, HLFR-00264*

### LLFR-00844 Missing envelope image file
The app must treat a missing or damaged PNG file of an envelope image as a missing PNG file of an analysis.

Note: The document isn't created, and the app asks the user to run the execution again (HLFR-00219).

*Parent: HLFR-00217, HLFR-00219*

### LLFR-00845 Size of the envelope images
An envelope image in a document must have the place and the size of a plot of an analysis.

*Parent: HLFR-00263, HLFR-00231*

### LLFR-00856 Shape of the envelope images
The PNG file of an envelope image must have the shape of LLFR-00744.

Note: The preview of the envelope filter window keeps the shape of the figure. The results saved before this rule have images with other shapes (LLFR-00745).

*Parent: HLFR-00264, HLFR-00231*

### LLFR-00846 Title of an envelope image
The title above an envelope image in a document must have its number, how many linear models it shows, how many are outside its axes, when there are any, and the kinds of objects of LLFR-00832.

Note: For example, `Envelope image 1: 48 of 48 linear models shown`. The navigation panel has the same title.

*Parent: HLFR-00263*

### LLFR-00847 Title of the case with its first image
The title of the section of a case with envelope images must be on the page of the first one.

Note: The plots of the analyses start on the page after the last image (LLFR-00457).

*Parent: HLFR-00263*

### LLFR-00687 PNG files of another execution
The app must count as missing the PNG files that are not from the execution of the partial KPI matrix.

Note: For example, those of an earlier execution, when the last one ran without the option of the PNG files.

*Parent: HLFR-00217*

### LLFR-00688 Damaged PNG file
The app must count as missing a PNG file that can not be read as an image.

*Parent: HLFR-00217*

### LLFR-00689 Files written by the generation
The generation must write only the documents and the summary table files.

Note: It neither runs an analysis nor creates a missing file.

*Parent: HLFR-00148, HLFR-00152*

### LLFR-00671 DELETED
DELETED

### LLFR-00459 Levels of the navigation
The navigation panel must list the introduction, the cases with the envelope images and the plots of each one below it, and the sections of HLFR-00253.

*Parent: HLFR-00150*

### LLFR-00800 Page of the lists of linear models
The two lists of a plot must start on the page after it.

Note: The plot and its titles fill their page.

*Parent: HLFR-00251*

### LLFR-00821 Title of the page of the lists
The page of the two lists of a plot must start with the title of the plot followed by ", linear models that did not pass".

*Parent: HLFR-00251*

### LLFR-00801 Titles of the lists of linear models
The two lists of a plot must have the titles "Acceptable" and "Unacceptable", in this order, each with its number of linear models.

*Parent: HLFR-00251*

### LLFR-00802 List of a linear model
A linear model must be only in the list of its worst result in the plot.

Note: This is the color of its curve (HLFR-00195). The diamond crossing counts too (HLFR-00240).

*Parent: HLFR-00251*

### LLFR-00803 Empty list of linear models
A list without linear models must show the text "none".

*Parent: HLFR-00251*

### LLFR-00804 Names in the lists of linear models
The lists of HLFR-00251 and the sections of HLFR-00253 must show the name of each linear model without its folder and its extension.

*Parent: HLFR-00251, HLFR-00253*

### LLFR-00805 Criteria of the lists
The lists of a plot must use the criteria of HLFR-00255.

Note: They then match the colors of the curves. The results saved before this matrix was added have no lists.

*Parent: HLFR-00251, HLFR-00255*

### LLFR-00806 Text of a criterion that was not met
Each criterion of HLFR-00252 must have the name of the KPI followed by its value, which has the light background of its result.

Note: For example, `phase margin (deg) = 21`. The limits are above the plot (HLFR-00254). The unacceptable linear models also show their acceptable KPIs.

*Parent: HLFR-00252*

### LLFR-00815 Line of a linear model in the lists
Each linear model in the lists of HLFR-00251 must have its criteria on the line of its name, in brackets after the name in bold.

Note: For example, `plm_a [lowest damping = 0.3778]`. A comma separates several criteria. The text goes on below when the page is too narrow. The owner asked for this on 2026-12-30.

*Parent: HLFR-00252*

### LLFR-00807 Reason of an unstable closed loop
When a margin is only unacceptable because of HLFR-00201, the text `(unstable closed loop)` must follow its value.

*Parent: HLFR-00252*

### LLFR-00808 Digits of the values in the lists
The values of HLFR-00252 must have four significant digits, or more when the rounded value would have another result.

Note: For example, 4.49996 with a limit of 4.5.

*Parent: HLFR-00252*

### LLFR-00809 Title of a section of linear models
The title of a section of HLFR-00253 must be that of the section of its case followed by ", linear models".

*Parent: HLFR-00253*

### LLFR-00810 Contents of a section of linear models
Each section of HLFR-00253 must start on a new page with the number of linear models that the execution analysed, above their names.

Note: The sub-filter of the summary tables doesn't change them.

*Parent: HLFR-00253*

### LLFR-00460 Contents of the introduction
The introduction must have the version of plat, the date, the manager with its information (LLFR-00500) and the list of the cases.

*Parent: HLFR-00151*

### LLFR-00783 Path of the manager in the introduction
The line "Analysis model manager" of the introduction must have the path of the file of the manager, as LLFR-00785 says.

*Parent: HLFR-00151*

### LLFR-00784 Path of the analysis model in the introduction
The line "Analysis model" of the introduction must have the path of the file of the analysis model, as LLFR-00785 says.

Note: The results only have the name of the file, so the app looks for it in the folder of the manager. When it isn't there, the line has only the name.

*Parent: HLFR-00151*

### LLFR-00785 Path from the version control folder
The path of a file or folder under version control in the introduction must start with the name of the folder in which its Git or SVN working copy starts.

Note: For example, `plat/models/nasa_gtm/a.m`. The path of one that isn't versioned (LLFR-00789), or whose working copy isn't on this computer, is the full one. The owner asked for this on 2026-12-30.

*Parent: HLFR-00151*

### LLFR-00788 Version in one line
The introduction must show the version of the manager and that of the analysis model each in one line, with the link of the repository and the revision separated by a hyphen between spaces.

Note: The lines are "Analysis model manager version" and "Analysis model version", below those of the files. Without a link, the line has only the revision. When the manager gives nothing about the version, there is no line.

*Parent: HLFR-00151*

### LLFR-00789 File that isn't versioned
When a file is in neither Git nor SVN, its line of LLFR-00788 must have the text "Not versioned".

*Parent: HLFR-00151*

### LLFR-00461 Cases in the introduction
The introduction must give for each case its model folder, index, envelope filter, configuration, number of linear models and date.

*Parent: HLFR-00151*

### LLFR-00792 Paths of the files of a case
The introduction must show the paths of the model folder, of the index and of the envelope filter of each case as LLFR-00785 says.

*Parent: HLFR-00151*

### LLFR-00793 Versions of the files of a case in the introduction
The introduction must show, below the path of each file of LLFR-00792, its version as LLFR-00788 and LLFR-00789 say.

Note: The results saved before this version of plat don't have it, so they have no such lines, and their paths are the full ones.

*Parent: HLFR-00151*

### LLFR-00777 Look of the tables of the introduction
The tables of the introduction must have a blue header with white bold letters, rows that alternate between light blue and white, and thin blue lines on all the borders of its cells, except as in LLFR-00781.

Note: This is the look of the blue table style of Excel that the owner chose on 2026-12-30, with the lines between the columns that they added on the same day.

*Parent: HLFR-00151, HLFR-00266*

### LLFR-00778 Titles of the columns of the introduction
The header of the tables of LLFR-00777 must have the titles "Information" and "Value", except as in LLFR-00780.

*Parent: HLFR-00151, HLFR-00266*

### LLFR-00779 Header on each page
When a table of LLFR-00777 goes on to another page, its header must be repeated there.

*Parent: HLFR-00151*

### LLFR-00780 Tables of the criteria
The introduction must show the criteria in the tables "Greater is better" and "Lower is better", with the columns "KPI", "Satisfactory", "Acceptable", "Unacceptable", "NaN" and "Inf".

Note: They look like those of the criteria definition tab, with the name of each analysis above its KPIs. A table without criteria is left out. The owner asked for this on 2026-12-30.

*Parent: HLFR-00200, HLFR-00189, HLFR-00266*

### LLFR-00781 Colors of the tables of the criteria
The cells of the tables of LLFR-00780 with the values, the NaN and the infinite value must have the light green, yellow or red background of their result.

Note: An acceptable cell without values, because the two values of the KPI are equal, has no color.

*Parent: HLFR-00200, HLFR-00194, HLFR-00266*

### LLFR-00782 Skipped criteria in the tables
The row of skipped criteria in the tables of LLFR-00780 must have, in place of its values, a text that says that they are skipped.

*Parent: HLFR-00200, HLFR-00204, HLFR-00266*

### LLFR-00786 Note below the tables of the criteria
Below the last table of LLFR-00780, the introduction must show the note "* No criteria: blue curves on the plots, white background on the summary table."

*Parent: HLFR-00200, HLFR-00232, HLFR-00266*

### LLFR-00787 Header with its first row
The header of a table of LLFR-00777 must be on the same page as the row below it.

*Parent: HLFR-00151*

### LLFR-00634 Values of the criteria in the introduction
The introduction must say for each KPI with criteria which values are green, yellow and red.

Note: These include the NaN and the infinite value.

*Parent: HLFR-00200*

### LLFR-00635 DELETED
DELETED

### LLFR-00693 DELETED
DELETED

### LLFR-00636 Introduction without criteria
Without a custom analysis and criteria file, the introduction must say that the summary tables have no colors.

*Parent: HLFR-00200*

### LLFR-00476 Case that can't be documented
When the files of a case can't be used, the generation must go on without that case.

*Parent: HLFR-00149*

### LLFR-00477 Message about the cases left out
When the generation ends, the app must name in a message each case that it left out, with the reason.

*Parent: HLFR-00149, HLFR-00067*

### LLFR-00462 Name of a tab
The name of a tab must be the title of the section of its case, without its start when it has more than 31 characters.

Note: 31 characters is the limit of Excel. A number tells two equal names apart.

*Parent: HLFR-00152, HLFR-00241*

### LLFR-00465 Name of a linear model in the table
A summary table must show the name of each linear model without its folder and its extension.

*Parent: HLFR-00164*

### LLFR-00463 Titles of the columns of a table
The title of a column of KPIs of an original analysis must be the name of the SISO system and the name of the KPI with its unit, separated by a comma.

Note: For example, `BL_at_elevator, gain margin (dB)`.

*Parent: HLFR-00164*

### LLFR-00464 Shared KPIs
A summary table must show the KPIs that several original analyses of a SISO system share only once.

Note: They are the Bode and the Nichols analyses, and the two maps.

*Parent: HLFR-00164*

### LLFR-00559 Titles of the custom columns
The title of a column of KPIs of a custom analysis must have the name of the analysis between those of the SISO system and of the KPI.

Note: For example, `BL_at_elevator, Poles map up to 5, lowest damping`.

*Parent: HLFR-00164*

### LLFR-00466 Values that Excel doesn't have
A summary table must show an infinite value and a KPI that doesn't exist as the texts `Inf`, `-Inf` and `NaN`.

*Parent: HLFR-00152, HLFR-00164*

### LLFR-00630 Criteria of the summary tables
The summary tables must have the colors of the criteria of the file chosen in the documentation panel.

Note: The plots of the documents keep the colors of the execution (LLFR-00623).

*Parent: HLFR-00197, HLFR-00198*

### LLFR-00631 KPIs that the documentation classifies
The generation must classify the KPIs that the partial KPI matrix has.

Note: The results saved before version 0.033 have no undershoot, so it has no color and does not count for the name of the linear model.

*Parent: HLFR-00195, HLFR-00197, HLFR-00198*

### LLFR-00632 Cells without criteria
A summary table must leave without color the cells of the KPIs without criteria and the names of the linear models without any.

*Parent: HLFR-00197, HLFR-00198*

### LLFR-00633 Tab of the introduction
The first tab of a summary table file must be that of the introduction, with the name "Introduction".

*Parent: HLFR-00199*

### LLFR-00857 Joined cells of the introduction
The introduction of a summary table file must show a table with fewer columns than those of the criteria by joining cells.

Note: All its tables then have the width and the lines of those of the documents.

*Parent: HLFR-00266*

### LLFR-00862 Place of the tab of the envelope images
The tab `envelope_images` must come right after that of the introduction.

*Parent: HLFR-00265*

### LLFR-00858 Text below an image in the tab
The tab `envelope_images` must show below each image how many linear models it shows, how many are outside its axes, when there are any, and the kinds of objects of LLFR-00832.

*Parent: HLFR-00265*

### LLFR-00859 Size of the images in the tab
The tab `envelope_images` must show each image without deforming it, in a space 640 pixels wide and 416 pixels high.

*Parent: HLFR-00265*

### LLFR-00860 Cases without envelope images
The tab `envelope_images` must leave out the cases without images.

*Parent: HLFR-00265*

### LLFR-00865 No envelope images
When no case has envelope images, the tab `envelope_images` must show the text "No case has envelope images."

*Parent: HLFR-00265*

### LLFR-00861 Image missing from the tab
When the PNG file of an envelope image is missing or damaged, the tab `envelope_images` must say so in the place of the image.

Note: The summary table file is still created.

*Parent: HLFR-00265, HLFR-00219*

### LLFR-00863 Summary table file without grid lines
Every tab of a summary table file must open in Excel without its grid lines.

Note: The owner asked for this on 2026-12-30.

*Parent: HLFR-00152*

### LLFR-00864 Borders of a summary table
Each written cell of the tab of a case must have a thin black border on its four sides.

Note: The owner asked for this on 2026-12-30.

*Parent: HLFR-00152*

### LLFR-00467 Variable missing from a subindex
When the subindex of a case lacks a variable of the definition or of the sub-filter, the app must leave out the summary table file of its manager.

*Parent: HLFR-00152, HLFR-00144*

### LLFR-00690 Case without its partial KPI matrix
A subfolder with a SISO matrix must count as a case without its partial KPI matrix when it has none for its most recent SISO matrix.

Note: For example, after a cancelled execution, also when older results are there.

*Parent: HLFR-00218*

### LLFR-00691 Document without a partial KPI matrix
The app must leave out the document of a manager when one of its cases has no partial KPI matrix.

Note: That file says which analyses the case has.

*Parent: HLFR-00217, HLFR-00218*

### LLFR-00692 Files of the other managers
Missing results must stop only the files of their own analysis model manager.

Note: Missing PNG files stop the document, but not the summary table.

*Parent: HLFR-00217, HLFR-00218*

### LLFR-00468 Message about a missing variable
When the app leaves out a summary table file (LLFR-00467), it must name the case and the variables in a message.

*Parent: HLFR-00152, HLFR-00067*

### LLFR-00694 Option in the warning about PNG files
The message about missing PNG files must ask the user to tick the option of the PNG files.

*Parent: HLFR-00219*

### LLFR-00871 Criteria that are compared
For each analysis of a case, the app must compare the criteria of the file chosen in the documentation panel with those of HLFR-00255.

Note: The two values, the NaN and the infinite value are compared. Skipped criteria count as none (LLFR-00641), so criteria that only one side has are different too.

*Parent: HLFR-00267*

### LLFR-00872 Moment of the warning
The warning of HLFR-00267 must come before the generation creates its files.

*Parent: HLFR-00267*

### LLFR-00873 Contents of the warning
The warning of HLFR-00267 must name each case with its analyses whose criteria are different.

Note: It also says that the documents need a new execution.

*Parent: HLFR-00267*

### LLFR-00874 Answers of the warning
The warning of HLFR-00267 must have the buttons "Create only the summary tables" and "Cancel", except as in LLFR-00876 and LLFR-00877.

*Parent: HLFR-00267*

### LLFR-00875 Cancel of the warning
When the user cancels the warning of HLFR-00267, the app must end the generation without creating a file.

*Parent: HLFR-00267*

### LLFR-00876 Documents of the other managers
Different criteria must stop only the documents of their own analysis model manager.

Note: When other managers still get their documents, the button that goes on has the text "Create the other files".

*Parent: HLFR-00267*

### LLFR-00877 Warning with nothing left to create
When the different criteria leave no file to create, the warning must be a message without a choice.

Note: For example, while the summary tables are unticked.

*Parent: HLFR-00267*

### LLFR-00878 Generation without documents
The app must compare the criteria of LLFR-00871 only while a format of the documents is ticked.

Note: The summary tables don't use the plots.

*Parent: HLFR-00267*

### LLFR-00879 Results that don't say their criteria
The app must treat results without the matrix of HLFR-00255 as results with the criteria of the documentation.

Note: They were saved before that matrix was added.

*Parent: HLFR-00267*

### LLFR-00880 Progress window during the warning
While the app shows the warning of HLFR-00267, the progress window of the documentation must be hidden.

*Parent: HLFR-00267, HLFR-00146*

## Full run

### LLFR-00695 What the full run needs
The full run must be unable to start while no MATLAB is chosen, the execution batch has no enabled case, neither a format nor the summary tables are ticked, or a generation of the documentation runs.

*Parent: HLFR-00220*

### LLFR-00696 Full run that can't start
When the user clicks the play button of the top panel while the full run can't start (LLFR-00695), the app must say why.

*Parent: HLFR-00220, HLFR-00067*

### LLFR-00697 Look of the play button of the full run
While the full run can't start (LLFR-00695), the play button of the top panel must look unavailable.

*Parent: HLFR-00220*

### LLFR-00698 Full run without the PNG files
When the user starts a full run while a format is ticked and the option of the PNG files is unticked, the app must ask whether to tick it.

Note: The documents need these files (HLFR-00217). The answers are to tick it and start, to start without it and to cancel. The question doesn't come again after a pause.

*Parent: HLFR-00220*

### LLFR-00881 Different criteria at the start of a full run
When the user starts a full run while the files of the analysis panel and of the documentation panel have different criteria for the analyses of its cases, the app must show the warning of HLFR-00267 before the execution.

Note: The full run then never waits for the user in the middle. The warning doesn't come again after a pause.

*Parent: HLFR-00267, HLFR-00220*

### LLFR-00882 Full run without the warning accepted
When the user cancels the warning of LLFR-00881 or it leaves no file to create, the app must leave everything as it was before the click on the play button.

*Parent: HLFR-00267, HLFR-00220*

### LLFR-00883 Different criteria at the end of a full run
At the end of the full run, the app must name the cases whose documents it left out because of different criteria.

Note: For example, older cases of the results folder.

*Parent: HLFR-00267, HLFR-00220*

### LLFR-00699 Full run after a pause
After a pause of the full run, the play button of the execute panel must continue it as that of the top panel does.

*Parent: HLFR-00220, HLFR-00102*

### LLFR-00700 Full run with failed cases
The full run must generate the documentation also when cases failed.

*Parent: HLFR-00220*

### LLFR-00701 Messages of the full run
The app must show the failed cases and the missing results of a full run together, at its end.

Note: A MATLAB that can't be started is told at once, because it stops the full run (LLFR-00331).

*Parent: HLFR-00220, HLFR-00067*

### LLFR-00702 Only one folder
When only one of the output folder and the results folder is chosen, the full run must use it for both.

*Parent: HLFR-00220*

### LLFR-00703 Different folders
When the output folder and the results folder are different, the full run must choose the output folder as the results folder.

Note: The documentation then shows what the execution created.

*Parent: HLFR-00220*

### LLFR-00733 Results in another folder
At the end of the full run, the app must name the enabled cases whose results are in another folder than the output folder.

Note: For example, when the user changes the output folder during a pause.

*Parent: HLFR-00220*

### LLFR-00704 Name of the new folder
The name of the new folder must be that of the session file without its extension or, without a file, `Session`, followed by the date of LLFR-00406.

Note: For example, `vs_law_Dec-29-2026_16h33`.

*Parent: HLFR-00223*

### LLFR-00705 New folder that already exists
When a folder with the name of LLFR-00704 already exists, the app must add a number before the date in the name of the new one.

*Parent: HLFR-00223*

### LLFR-00706 Folder that can't be created
When the new folder can't be created, the app must say why in a message in place of starting the full run.

*Parent: HLFR-00223, HLFR-00067*

### LLFR-00707 Pause button of the top panel
The pause button of the top panel must be available only while the execution runs.

Note: The generation of the documentation has no pause.

*Parent: HLFR-00221*

### LLFR-00708 Cancel button of the top panel
The cancel button of the top panel must be available only while the execution runs or is paused and while the full run generates the documentation.

*Parent: HLFR-00222*

### LLFR-00709 Cancel during the documentation
When the user cancels the full run while it generates the documentation, the app must keep the states and the files of the execution.

*Parent: HLFR-00222*

### LLFR-00710 One progress window
During a full run, the app must show its progress window in place of those of the execution and of the documentation.

*Parent: HLFR-00224*

### LLFR-00711 Bar of the documentation
The bar of the documentation must count the linear models of the cases already documented among those of all the cases of the results folder.

Note: Before the generation starts, its total is that of the execution batch.

*Parent: HLFR-00224*

### LLFR-00712 Value of the percentage of the full run
The percentage of the full run must be rounded down to a whole number, of at most 99 until the full run ends.

*Parent: HLFR-00228*

### LLFR-00713 Buttons of the window of the full run
The continue, pause and cancel buttons of the progress window of the full run must do the same as the play, pause and cancel buttons of the top panel.

*Parent: HLFR-00224, HLFR-00221, HLFR-00222*

## Speed of the dialogs

### LLFR-00725 Panels loaded in advance
On macOS, the app must load the open and the save panels of the system after its main window opens, without showing them.

Note: The first dialog of a program is slow because the system loads them then. A click in the first instants can still be slower.

*Parent: HLFR-00227*

## Icon and splash screen

### LLFR-00726 Drawing of the icon
The icon must be a pole map with two red pitangas and an orange one, seen from below, in the place of the poles.

Note: The four sepals of each pitanga are the X of a pole. The owner chose the drawing on 2026-12-29.

*Parent: HLFR-00229*

### LLFR-00732 Outline of the icon
The icon must have the outline and the margins of the icons of macOS.

Note: macOS makes an icon with another outline smaller and puts it on a dark plate.

*Parent: HLFR-00229*

### LLFR-00727 Files of the icon
The executables must be built with the files of `src/view/images`: `app_icon.icns` on macOS and `app_icon.ico` on Windows.

Note: With PyInstaller, `--icon` gives the icon and `--add-data` adds the folder of the images.

*Parent: HLFR-00229*

### LLFR-00728 Drawing of the splash screen
The splash screen must show a pole map with five pitangas in the place of the poles, the name "Plat" and the text "Linear analysis".

*Parent: HLFR-00230*

### LLFR-00729 Start of the splash screen
The app must show the splash screen before it loads its panels and its controllers.

Note: Loading them is most of the time of the start.

*Parent: HLFR-00230*

### LLFR-00730 End of the splash screen
The splash screen must close when the main window appears.

*Parent: HLFR-00230*

### LLFR-00734 Libraries that the start doesn't need
The app must open its main window without loading the libraries of the files, of the plots and of the documents.

Note: They are SciPy, matplotlib, Pillow, reportlab, python-docx and openpyxl. Loading them takes longer than all the rest of the start.

*Parent: HLFR-00230*

### LLFR-00735 Libraries loaded in the background
After its main window opens, the app must load the libraries of LLFR-00734 in the background.

Note: The first file, plot or document then doesn't wait for them.

*Parent: HLFR-00230*

### LLFR-00736 List of fonts kept
The executables must keep the list of fonts of matplotlib between launches, in the folder of the data of the app.

Note: PyInstaller gives matplotlib a new folder at each launch, and matplotlib then searches all the fonts of the computer again, which took 12 seconds.

*Parent: HLFR-00230*

### LLFR-00731 Missing image
When an image of the icon or of the splash screen can't be read, the app must start without it.

*Parent: HLFR-00230*

## Errors

### LLFR-00135 Message contents
When a file causes a problem, the message of the app must hold the name of the file and the reason of the problem.

*Parent: HLFR-00067*

## Files in use

### LLFR-00753 Panels of the files in use
The files of HLFR-00242 must be those chosen in the filtering, analysis and documentation panels.

Note: The envelope filter is that of the filtering panel or the sub-filter of the documentation panel. The custom analysis and criteria file is that of the analysis panel or of the documentation panel. Only the documentation panel has a summary table definition. The elements of the filter set and the cases don't count.

*Parent: HLFR-00242*

### LLFR-00754 Window that is already open
When the window of a button of HLFR-00242 is already open, the button must only bring it to the front.

Note: The window keeps its file and its changes.

*Parent: HLFR-00242, HLFR-00243*

### LLFR-00755 File in use that can't be opened
When the file in use can't be opened, the app must say why in a message.

*Parent: HLFR-00242, HLFR-00067*

### LLFR-00770 Window without its file in use
When the file in use can't be opened, the app must open the window empty.

*Parent: HLFR-00242*

### LLFR-00756 Contents of the question about two files
The question of HLFR-00243 must show the name of each file with its panel.

Note: When both files have the same name, it shows their paths.

*Parent: HLFR-00243*

### LLFR-00757 Cancel of the question about two files
When the user cancels the question of HLFR-00243, the app must leave the window closed.

*Parent: HLFR-00243*

## Window in use

### LLFR-00655 Focus after any dialog
The focus must also return to the creation or definition window after a cancelled dialog, a question or a message of that window.

*Parent: HLFR-00209*

### LLFR-00849 Creation windows in full screen
While the main window is in full screen, a creation or definition window must open over it.

Note: On macOS, a window with its own full screen button would open in another space, which macOS leaves when a dialog closes. The window then seems to be minimized.

*Parent: HLFR-00209*

### LLFR-00850 Window in front after a dialog
After a dialog of a creation or definition window has disappeared, the app must show that window in front of the main window.

*Parent: HLFR-00209*

### LLFR-00661 Dialog that closes without flickering
While a dialog of a creation or definition window disappears, the app must keep the order of its windows on the screen.

Note: macOS fades its dialogs out. A window raised in the meantime covers the dialog at once, which the user sees as a flicker.

*Parent: HLFR-00209*

### LLFR-00869 Window kept in front during a dialog
From the moment that a dialog of a creation or definition window opens until it has disappeared, the app must keep that window in front of the main window.

Note: macOS raises the main window when the user confirms that a file is replaced, before the dialog closes. The window seemed to be minimized and to come back.

*Parent: HLFR-00209*

## Last folders

### LLFR-00147 Last folder of each operation
A dialog that opens a file, chooses a folder or saves a new file must start in the folder that the user last chose in the same operation.

Note: The same button or the same kind of file is the same operation, and so is the search for all the moved files (LLFR-00009).

*Parent: HLFR-00069*

### LLFR-00186 Folder of a file that was already saved
The dialog that saves a session, a filter set, an analysis set, an envelope filter, a summary table definition, custom analyses or an execution batch that already have a file must start in the folder of that file.

*Parent: HLFR-00069*

### LLFR-00148 Last folders kept
The app must keep the last folder of each operation after it closes.

*Parent: HLFR-00069*

### LLFR-00149 Operation without a last folder
When an operation has no last folder, or that folder no longer exists, its dialog must start in the last folder of any operation.

*Parent: HLFR-00069*

### LLFR-00251 First folder of the MATLAB choice
When no MATLAB was chosen before, the dialog that chooses it must start in the folder in which MATLAB is usually installed.

Note: For example, `/Applications` on macOS and `C:\Program Files\MATLAB` on Windows.

*Parent: HLFR-00069*

### LLFR-00150 First folder of a saved index
When no index was saved before, the dialog that saves the index must start in the folder of the models to index.

*Parent: HLFR-00069*
