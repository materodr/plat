# High-Level Functional Requirements

Prefix: `HLFR`. Prefixes and files: see [README.md](README.md).
Rules for creating and changing functional requirements: LLPR-00047, LLPR-00012, LLPR-00048 in [low_level_process_requirements.md](low_level_process_requirements.md).
The low-level requirements that refine these are in [low_level_functional_requirements.md](low_level_functional_requirements.md).

## Layout

### HLFR-00001 Main panels
The main window must show the top panel across its full width, with the filtering panel below it on the left and the analysis panel below it on the right.

### HLFR-00002 Top panel groups
The top panel must show its buttons in two groups: new, save and open in the first, and index, envelope filter and criteria table creation in the second.

## Session

### HLFR-00003 New session
The new button must return the app to its empty initial state.

### HLFR-00004 Save session
The save button must save the user's current choices, as file paths, folder paths and ticks, to a session file.

### HLFR-00005 Open session
The open button must restore the choices held in a saved session file.

### HLFR-00006 Unsaved changes
The app must ask for confirmation before an action discards unsaved changes.

## Index creation

### HLFR-00007 Index window
The index creation button must open the index creation in a separate window.

### HLFR-00008 Index inputs
The index creation window must let the user choose a seed model and the models to index, either as a folder or as a group of files selected from one folder.

### HLFR-00009 Index start
The index creation window must show a button that starts the creation once the seed model and the models to index are chosen.

### HLFR-00010 Index progress
The app must show a progress window while it creates an index.

### HLFR-00011 Index cancel
The progress window must let the user cancel the index creation.

### HLFR-00012 Index variables
The index creation must take its list of variables from the first column of the `y_trim` cell matrix of the seed model.

### HLFR-00013 Index values
The index creation must read the value of each listed variable from the `y_trim` of every chosen plant linear model, including those in all the subfolders of a chosen folder.

### HLFR-00014 Complete models
The index must hold only the models that have every variable of the seed model.

### HLFR-00015 Repeated names
The index must hold only the first of the models that share a file name.

### HLFR-00016 Index file
The index file must be a `.mat` file with one cell matrix that holds the variable names in its first row, the model file names in its first column and the values in the other cells.

### HLFR-00017 Index file name
The name of an index file must be `Index_` followed by the name that the user chooses.

### HLFR-00018 Warning list
The app must show, after an index is created, a list of the skipped models with the reason for each.

## Envelope filter creation

### HLFR-00019 Envelope window
The envelope filter creation button must open the envelope filter creation in a separate window.

### HLFR-00020 New filter
The envelope filter creation window must let the user start an empty envelope filter.

### HLFR-00021 Open filter
The envelope filter creation window must let the user open a saved envelope filter file.

### HLFR-00022 Opened filter contents
The envelope filter creation window must fill the configuration variable list, the flight envelope variable list, the configuration menu and the limits table from the envelope filter file that the user opens.

### HLFR-00023 Opened filter editing
The envelope filter creation window must let the user edit an opened envelope filter.

### HLFR-00024 Envelope index
The envelope filter creation must list the variables of the index file that the user chooses.

### HLFR-00025 Configuration variables
The envelope filter creation must let the user choose the variables that define the aircraft configuration.

### HLFR-00026 Flight envelope variables
The envelope filter creation must let the user choose the variables that define the flight envelope.

### HLFR-00027 Configuration combinations
The envelope filter creation must form the aircraft configurations from all the combinations of the values that the configuration variables have in the index.

### HLFR-00028 Configuration menu
The envelope filter creation must let the user choose the configuration to edit from a drop-down menu of all the combinations.

### HLFR-00029 Envelope limits
The envelope filter creation must let the user set, for each configuration, a "greater than or equal to" value and a "less than or equal to" value for each flight envelope variable, as a number, `Inf` or `-Inf`.

### HLFR-00030 Configuration variable change
The envelope filter creation must ask for confirmation before a change of the configuration variables clears the limits.

### HLFR-00031 Pass all
The envelope filter creation must let the user pass all the models of a configuration, which fills its limits with `-Inf` and `Inf`.

### HLFR-00032 Block all
The envelope filter creation must let the user block all the models of a configuration, which fills its limits with `Inf` and `-Inf`.

### HLFR-00033 Row skip
The envelope filter creation must let the user turn off the filter of one flight envelope variable in one configuration.

### HLFR-00034 Limit copy
The envelope filter creation must let the user copy the limits of one configuration to others.

### HLFR-00035 Rounding
The envelope filter creation must round every limit and configuration value to three decimals.

### HLFR-00036 Rounding notice
The envelope filter creation window must tell the user that values are rounded to three decimals.

### HLFR-00037 Save filter
The envelope filter creation window must let the user save the envelope filter to a file.

### HLFR-00038 Complete limits
The app must save an envelope filter only when every limit of every configuration is filled.

### HLFR-00039 Limit order
The app must save an envelope filter only when each "greater than or equal to" value is lower than its "less than or equal to" value, except for the pair `Inf` and `-Inf` of a blocked configuration.

### HLFR-00040 Envelope filter file
The envelope filter file must be a `.mat` file that holds one cell matrix for each aircraft configuration, named after that configuration.

### HLFR-00041 Envelope table
Each cell matrix of a configuration must hold the flight envelope variables in its first column, the "greater than or equal to" values in its second and the "less than or equal to" values in its third.

### HLFR-00042 Envelope filter file name
The name of an envelope filter file must be `EnvFilter_` followed by the name that the user chooses.

## Criteria table creation

### HLFR-00043 Criteria table placeholder
The criteria table creation button must be shown disabled.

## Filtering panel

### HLFR-00044 Model folder
The filtering panel must let the user choose the folder of the plant linear models.

### HLFR-00045 Model count
The filtering panel must show the number of plant linear models in the chosen folder and all its subfolders.

### HLFR-00046 Index choice
The filtering panel must let the user choose the index file that maps the models of the folder.

### HLFR-00047 Models in the index and the folder
The filtering panel must show the number of models that are in both the chosen index and the chosen folder.

### HLFR-00048 Models missing from the folder
The filtering panel must show the number of models that are in the chosen index but not in the chosen folder.

### HLFR-00049 Models missing from the index
The filtering panel must show the number of models that are in the chosen folder but not in the chosen index.

### HLFR-00050 Model lists
A click on the number of models in the folder, in both the index and the folder, missing from the folder, missing from the index or passing the filters must open a window that lists those models.

### HLFR-00051 Model list paths
The model list window must show the file name of each model and, for the models in the chosen folder, the path relative to that folder.

### HLFR-00052 Model list search
The model list window must let the user search its models by typing, with tolerance for small typing errors.

### HLFR-00053 Envelope filter choice
The filtering panel must let the user choose an envelope filter file to apply to the models.

### HLFR-00054 Envelope check
The envelope filter must pass only the models whose values are within the limits of their aircraft configuration.

### HLFR-00055 Configuration tick boxes
The filtering panel must show one tick box for each aircraft configuration of the chosen envelope filter.

### HLFR-00056 Configuration filter
The configuration filter must pass only the models whose aircraft configuration is ticked.

### HLFR-00057 Filtered count
The filtering panel must show the number of models that pass the active filters.

### HLFR-00058 Filtering names
The filtering panel must show the names of the chosen model folder, index file and envelope filter file.

## Filter batch

### HLFR-00059 Add to filter batch
The filtering panel must let the user add its current choices to the filter batch as one element.

### HLFR-00060 Filter batch list
The filtering panel must list the elements of the filter batch at its end.

### HLFR-00061 Save filter batch
The filtering panel must let the user save the filter batch to its own file.

### HLFR-00062 Open filter batch
The filtering panel must let the user open a saved filter batch file.

## Errors

### HLFR-00063 Problem messages
The app must tell the user which file caused a problem and why.
