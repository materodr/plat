# Low-Level Functional Requirements

Prefix: `LLFR`. Prefixes and files: see [README.md](README.md).
Rules for creating and changing functional requirements: LLPR-00047, LLPR-00012, LLPR-00048 in [low_level_process_requirements.md](low_level_process_requirements.md).
Each requirement names its parent in [high_level_functional_requirements.md](high_level_functional_requirements.md).

## Layout

### LLFR-00001 Top panel position
The top panel must span the full width of the main window, above the other two panels.

*Parent: HLFR-00001*

### LLFR-00002 Side panels
The filtering panel and the analysis panel must fill the space below the top panel side by side, with the filtering panel on the left.

*Parent: HLFR-00001*

### LLFR-00003 Empty analysis panel
The analysis panel must show only its title.

Note: The functions of this panel are still to be specified with the owner.

*Parent: HLFR-00001*

### LLFR-00004 Session buttons
The first group of the top panel must hold the buttons "New", "Save" and "Open", in this order.

*Parent: HLFR-00002*

### LLFR-00005 Creation buttons
The second group of the top panel must hold the buttons "Index", "Envelope filter" and "Criteria table", in this order.

*Parent: HLFR-00002*

## Session

### LLFR-00006 New session clears the choices
When the user clicks "New", the app must clear every choice of the filtering panel and the filter batch.

*Parent: HLFR-00003*

### LLFR-00007 Session file contents
The session file must hold the path of the model folder, the path of the index file, the path of the envelope filter file, the ticks of the configurations and the elements of the filter batch.

*Parent: HLFR-00004*

### LLFR-00008 Session restored
When the user opens a session file, the app must replace the current choices and the filter batch with those of the file.

*Parent: HLFR-00005*

### LLFR-00009 Moved files
When a path held in an opened session file or filter batch file doesn't exist, the app must ask the user where the file or folder is.

*Parent: HLFR-00005, HLFR-00062*

### LLFR-00010 Unsaved session
When the current choices differ from those of the last saved or opened session, the app must ask for confirmation before it starts a new session, opens a session or closes.

*Parent: HLFR-00006*

### LLFR-00011 Unsaved envelope filter
When the envelope filter has changes that aren't saved, the envelope filter creation window must ask for confirmation before it starts a new filter, opens a filter or closes.

*Parent: HLFR-00006*

## Index creation

### LLFR-00012 Index creation window
When the user clicks "Index", the app must open a window with the title "Index creation".

*Parent: HLFR-00007*

### LLFR-00013 Seed model button
The index creation window must have a button that opens a file dialog in which the user chooses one seed model.

*Parent: HLFR-00008*

### LLFR-00014 Folder button of the index
The index creation window must have a button that opens a dialog in which the user chooses the folder of the models to index.

*Parent: HLFR-00008*

### LLFR-00015 Files button of the index
The index creation window must have a button that opens a file dialog in which the user can select several models of one folder.

Note: The dialog is that of the operating system, with Ctrl (Cmd on macOS) and Shift for several files.

*Parent: HLFR-00008*

### LLFR-00016 New selection replaces the earlier one
When the user chooses a folder or a group of files, the index creation window must use it in place of the earlier folder or group.

*Parent: HLFR-00008*

### LLFR-00017 Plant linear model files
The app must count as a plant linear model only a `.mat` file whose name starts with `plm`, in uppercase or lowercase letters.

*Parent: HLFR-00008, HLFR-00013, HLFR-00045*

### LLFR-00018 Refused selection
When the user selects as the seed model or as a model to index a file that isn't a plant linear model (LLFR-00017), the index creation window must refuse the file with a message that says why.

*Parent: HLFR-00008, HLFR-00063*

### LLFR-00019 Seed model in the index
The index must hold the seed model only when it is one of the models to index.

*Parent: HLFR-00008*

### LLFR-00020 Start button hidden
The index creation window must hide the start button while the seed model or the models to index aren't chosen.

*Parent: HLFR-00009*

### LLFR-00021 Index file chosen at the start
When the user clicks the start button, the app must ask for the folder and the name of the index file before it reads the models.

*Parent: HLFR-00009, HLFR-00017*

### LLFR-00022 Progress numbers
The progress window must show the number of models already processed and the total number of models to index.

*Parent: HLFR-00010*

### LLFR-00023 Cancelled index
When the user cancels the index creation, the app must stop it without writing an index file.

*Parent: HLFR-00011*

### LLFR-00024 Seed model without y_trim
When the chosen seed model has no `y_trim` cell matrix with two columns, the index creation window must refuse it with a message that says why.

*Parent: HLFR-00012, HLFR-00063*

### LLFR-00025 Values from the second column
The index creation must take the value of a variable from the second column of `y_trim`, in the row whose first column holds the name of the variable.

*Parent: HLFR-00013*

### LLFR-00026 Subfolders of any depth
When the user chooses a folder, the app must look for plant linear models in the folder and in its subfolders of every depth.

*Parent: HLFR-00013, HLFR-00045*

### LLFR-00027 Values without rounding
The index must hold each value as it is stored in the model, without rounding.

*Parent: HLFR-00013*

### LLFR-00028 Model without a variable
When a model lacks one or more variables of the seed model, the index creation must skip it.

*Parent: HLFR-00014*

### LLFR-00029 Model with a value that isn't a number
When a model has, for a variable of the seed model, a value that isn't a number, such as a text or `NaN`, the index creation must skip it.

*Parent: HLFR-00014*

### LLFR-00030 Unreadable model
When a model can't be read or has no `y_trim`, the index creation must skip it.

*Parent: HLFR-00014*

### LLFR-00031 First of the repeated names
When several plant linear models share a file name, the app must use the first one in the alphabetical order of their paths relative to the chosen folder.

*Parent: HLFR-00015, HLFR-00047*

### LLFR-00032 Name of the index matrix
The cell matrix of the index file must have the name `index`.

*Parent: HLFR-00016*

### LLFR-00033 First cell of the index
The cell in the first row and first column of the index must hold the text `model`.

*Parent: HLFR-00016*

### LLFR-00034 Prefix of the index file
When the name that the user chooses for an index file doesn't start with `Index_`, the app must add `Index_` before it.

*Parent: HLFR-00017*

### LLFR-00035 Reasons of the warning list
The warning list must give as the reason of a skipped model one of these: repeated file name, missing variables, value that isn't a number, or file that can't be read.

*Parent: HLFR-00018*

### LLFR-00036 Missing variables named
The warning list must name the variables that a skipped model lacks.

*Parent: HLFR-00018*

## Envelope filter creation

### LLFR-00037 Envelope filter creation window
When the user clicks "Envelope filter", the app must open a window with the title "Envelope filter creation".

*Parent: HLFR-00019*

### LLFR-00038 New filter empties the window
When the user starts a new envelope filter, the window must empty both variable lists, the configuration menu and the limits table.

*Parent: HLFR-00020*

### LLFR-00039 Open button of the filter
The envelope filter creation window must have a button that opens a file dialog in which the user chooses a saved envelope filter file.

*Parent: HLFR-00021*

### LLFR-00040 Configurations of an opened filter
The envelope filter creation window must read the configuration variables and the configurations of an opened filter from its `configurations` matrix (LLFR-00068).

*Parent: HLFR-00022*

### LLFR-00041 Opened filter without an index
The envelope filter creation window must let the user edit the limits of an opened filter while no index file is chosen.

*Parent: HLFR-00023*

### LLFR-00042 Available variables
The envelope filter creation window must list, as available variables, the variables of the chosen index that are in neither the configuration list nor the flight envelope list.

*Parent: HLFR-00024*

### LLFR-00043 One list for each variable
The envelope filter creation window must keep each variable in at most one of the configuration list and the flight envelope list.

*Parent: HLFR-00025, HLFR-00026*

### LLFR-00044 Variables needed to save
The app must save an envelope filter only when each of its two variable lists has at least one variable.

*Parent: HLFR-00025, HLFR-00026, HLFR-00037*

### LLFR-00045 Configuration values
The values of a configuration variable must be its distinct values in the index after rounding to three decimals.

*Parent: HLFR-00027, HLFR-00035*

### LLFR-00046 Combinations without models
The configuration menu must include the combinations that no model of the index has.

*Parent: HLFR-00027*

### LLFR-00047 Added flight envelope variable
When the user adds a flight envelope variable, the window must add an empty row for it to the limits table of every configuration.

*Parent: HLFR-00026, HLFR-00029*

### LLFR-00048 Removed flight envelope variable
When the user removes a flight envelope variable, the window must delete only the row of that variable from the limits table of every configuration.

*Parent: HLFR-00026, HLFR-00029*

### LLFR-00049 Menu texts
The configuration menu must show each configuration as the name and value of each configuration variable, separated by commas.

Note: For example, `flap 10, slat 20`.

*Parent: HLFR-00028*

### LLFR-00050 Limits table
The limits table must show, for the configuration chosen in the menu, one row for each flight envelope variable with its name, its "greater than or equal to" value and its "less than or equal to" value.

*Parent: HLFR-00029*

### LLFR-00051 Infinite limits typed
The limits table must accept `Inf` and `-Inf` typed in uppercase or lowercase letters.

*Parent: HLFR-00029*

### LLFR-00052 Invalid limit
When the user leaves a limit box whose text isn't a number, `Inf` or `-Inf`, the window must show a message that the value isn't valid.

*Parent: HLFR-00029*

### LLFR-00053 Confirmed change of configuration variables
When the user confirms a change of the configuration variables, the window must form the configurations again with empty limits.

*Parent: HLFR-00030*

### LLFR-00054 Cancelled change of configuration variables
When the user doesn't confirm a change of the configuration variables, the window must keep the lists and the limits as they were.

*Parent: HLFR-00030*

### LLFR-00055 Pass all button
When the user chooses to pass all the models of a configuration, the window must fill every row of its limits table with `-Inf` as the "greater than or equal to" value and `Inf` as the "less than or equal to" value.

*Parent: HLFR-00031*

### LLFR-00056 Block all button
When the user chooses to block all the models of a configuration, the window must fill every row of its limits table with `Inf` as the "greater than or equal to" value and `-Inf` as the "less than or equal to" value.

*Parent: HLFR-00032*

### LLFR-00057 Row skip option
When the user turns off the filter of a row of the limits table, the window must fill that row with `-Inf` as the "greater than or equal to" value and `Inf` as the "less than or equal to" value.

*Parent: HLFR-00033*

### LLFR-00058 Copy targets
When the user copies the limits of a configuration, the window must let the user choose the configurations that receive them.

*Parent: HLFR-00034*

### LLFR-00059 Rounding of a typed limit
When the user leaves a limit box that holds a number with more than three decimals, the window must replace it with the number rounded to three decimals.

*Parent: HLFR-00035*

### LLFR-00060 Rounding text
The envelope filter creation window must show, next to the limits table, a text that says that values are rounded to three decimals.

*Parent: HLFR-00036*

### LLFR-00061 Name proposed for an opened filter
When the user saves an opened envelope filter, the file dialog must propose the name of the opened file.

*Parent: HLFR-00037*

### LLFR-00062 Replacing a filter file
When the user saves an envelope filter with the name of an existing file, the app must ask for confirmation before it replaces the file.

*Parent: HLFR-00037*

### LLFR-00063 Message about empty limits
When the user tries to save an envelope filter with empty limits, the app must name in a message the configurations and the variables whose limits are empty.

*Parent: HLFR-00038*

### LLFR-00064 Message about the limit order
When the user tries to save an envelope filter with limits that fail HLFR-00039, the app must name in a message the configurations and the variables of those limits.

*Parent: HLFR-00039*

### LLFR-00065 Names of the configuration matrices
The name of the cell matrix of a configuration must be the name and value of each configuration variable, joined by underscores.

Note: For example, `flap10_slat20`.

*Parent: HLFR-00040*

### LLFR-00066 Numbers in the configuration names
The name of a configuration must write the decimal point as `p` in a positive value and as `n` in a negative value, with `n0` after a negative whole value.

Note: For example, 2.5 is `2p5`, -2.5 is `2n5` and -10 is `10n0`, as in the file names of the GTM linear models.

*Parent: HLFR-00040*

### LLFR-00067 Configuration name too long
When the name of a configuration would have more than 63 characters, the app must refuse to save the filter with a message that asks for fewer configuration variables.

Note: 63 characters is the limit of MATLAB for the name of a variable.

*Parent: HLFR-00040*

### LLFR-00068 Configurations matrix
The envelope filter file must also hold a cell matrix named `configurations`, with the names of the configuration variables in its first row, the names of the configurations in its first column and the values in the other cells.

*Parent: HLFR-00040*

### LLFR-00069 Row order of the envelope table
The rows of the cell matrix of a configuration must follow the order of the flight envelope variable list.

*Parent: HLFR-00041*

### LLFR-00070 Prefix of the envelope filter file
When the name that the user chooses for an envelope filter file doesn't start with `EnvFilter_`, the app must add `EnvFilter_` before it.

*Parent: HLFR-00042*

## Criteria table creation

### LLFR-00071 Criteria table button tip
While the mouse is over the "Criteria table" button, the app must show a tip that says that the function isn't available yet.

*Parent: HLFR-00043*

## Filtering panel

### LLFR-00072 Folder button of the filtering panel
The filtering panel must have a button that opens a dialog in which the user chooses the model folder.

*Parent: HLFR-00044*

### LLFR-00073 Repeated names in the model count
The number of models in the folder must count every plant linear model, including those that share a file name.

*Parent: HLFR-00045*

### LLFR-00074 Invalid index file
When the file chosen as the index doesn't have the format of HLFR-00016, the app must refuse it with a message that says why.

*Parent: HLFR-00046, HLFR-00063*

### LLFR-00075 Models compared by file name
The app must compare the models of the index with those of the folder by their file names.

*Parent: HLFR-00047, HLFR-00048, HLFR-00049*

### LLFR-00076 File names counted once
The numbers of models in both the index and the folder, missing from the folder and missing from the index must count each file name once.

*Parent: HLFR-00047, HLFR-00048, HLFR-00049*

### LLFR-00077 Model list window
The model list window must have as its title the description of the number that the user clicked.

*Parent: HLFR-00050*

### LLFR-00078 Two columns of the model list
The model list window must show the file name and the relative path of each model in two columns.

*Parent: HLFR-00051*

### LLFR-00079 Models without a path
For a model that isn't in the chosen folder, the model list window must leave the relative path empty.

*Parent: HLFR-00051*

### LLFR-00080 Search box
The model list window must have a search box directly below the list.

*Parent: HLFR-00052*

### LLFR-00081 Filter while typing
Each time the text in the search box changes, the model list window must show only the models that match the text.

*Parent: HLFR-00052*

### LLFR-00082 Empty search
When the search box is empty or has only spaces, the model list window must show all its models.

*Parent: HLFR-00052*

### LLFR-00083 No matching models
When no model matches the text in the search box, the model list window must show the text "No matching models".

*Parent: HLFR-00052*

### LLFR-00084 Text that is searched
The search must compare the typed text with the file name and the relative path of each model.

*Parent: HLFR-00052*

### LLFR-00085 Uppercase and lowercase in the search
The search must ignore the difference between uppercase and lowercase letters.

*Parent: HLFR-00052*

### LLFR-00086 Separators in the search
The search must ignore underscores, hyphens, dots and slashes in the typed text, and these characters and spaces in the names and paths.

*Parent: HLFR-00052*

### LLFR-00087 Search words
The search must split the typed text into search words at each space.

*Parent: HLFR-00052*

### LLFR-00088 Every search word matches
A model must match the search only when every search word matches it, in any order.

Note: For example, `lc1 flap15 2000` finds the models with load case 1, flaps 15 and altitude 2000 ft.

*Parent: HLFR-00052*

### LLFR-00089 Part of a name
A search word must match a model when it appears anywhere in the file name or the relative path.

*Parent: HLFR-00052*

### LLFR-00090 Typing errors
When no model matches the typed text exactly, a search word of 4 or more characters must also match a part of a name or path that differs from it by at most one wrong, missing or extra character for every full 4 characters of the word.

Note: In names made mostly of numbers, such as those of the GTM models, `alt2000` would otherwise also find `alt5000`.

*Parent: HLFR-00052*

### LLFR-00091 Order of the search results
The model list window must show the models whose file name starts with the first search word before the other models that match.

*Parent: HLFR-00052*

### LLFR-00092 Envelope filter after the index
The filtering panel must enable the choice of the envelope filter only while an index file is chosen.

*Parent: HLFR-00053*

### LLFR-00093 Invalid envelope filter file
When the file chosen as the envelope filter doesn't have the format of HLFR-00040 and HLFR-00041, the app must refuse it with a message that says why.

*Parent: HLFR-00053, HLFR-00063*

### LLFR-00094 Envelope variables missing from the index
When the chosen index lacks a variable of the chosen envelope filter, the app must refuse the filter with a message that names the variable.

*Parent: HLFR-00053, HLFR-00063*

### LLFR-00095 Configuration of a model
The configuration of a model must be the one whose values equal the values of the model in the index, rounded to three decimals.

*Parent: HLFR-00054, HLFR-00056*

### LLFR-00096 Model without a configuration
The app must block a model whose configuration isn't in the chosen envelope filter.

*Parent: HLFR-00054, HLFR-00056*

### LLFR-00097 Comparison with the limits
The envelope filter must compare each value of the index, rounded to three decimals, with its limits, and accept a value equal to a limit.

*Parent: HLFR-00054*

### LLFR-00098 Tick boxes at the start
When the user chooses an envelope filter, the filtering panel must show all its tick boxes ticked.

*Parent: HLFR-00055*

### LLFR-00099 Models of each configuration
The filtering panel must show beside each tick box the number of models in both the index and the folder that have that configuration.

*Parent: HLFR-00055*

### LLFR-00100 Tick boxes without models
The filtering panel must also show the tick boxes of the configurations that no model has.

*Parent: HLFR-00055*

### LLFR-00101 No filter chosen
While no index file is chosen, the app must pass every model of the folder.

*Parent: HLFR-00057*

### LLFR-00102 Models outside the index
While an index file is chosen, the app must pass only models that are in both the index and the folder.

*Parent: HLFR-00057*

### LLFR-00103 Filtered count updated
Each time a choice of the filtering panel changes, the app must update the number of models that pass the filters.

*Parent: HLFR-00057*

### LLFR-00104 Names without paths
The filtering panel must show the names of the folder and of the files without the path that leads to them.

*Parent: HLFR-00058*

## Filter batch

### LLFR-00105 Element of the filter batch
An element of the filter batch must hold the path of the model folder, the path of the index file, the path of the envelope filter file and the ticks of the configurations.

*Parent: HLFR-00059*

### LLFR-00106 Folder needed for the batch
The filtering panel must enable the button that adds to the filter batch only while a model folder is chosen.

*Parent: HLFR-00059*

### LLFR-00107 Text of a batch element
The filter batch list must show for each element the names of its folder, its index file and its envelope filter file, and its ticked configurations.

*Parent: HLFR-00060*

### LLFR-00108 Position of the filter batch
The filter batch list must be the last part of the filtering panel, from top to bottom.

*Parent: HLFR-00060*

### LLFR-00109 Filter batch file contents
The filter batch file must hold all the elements of the filter batch, in the order of the list.

*Parent: HLFR-00061*

### LLFR-00110 Opened filter batch
When the user opens a filter batch file, the app must replace the filter batch with that of the file.

*Parent: HLFR-00062*

## Errors

### LLFR-00111 Message contents
When a file causes a problem, the message of the app must hold the name of the file and the reason of the problem.

*Parent: HLFR-00063*
