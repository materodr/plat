# High-Level Functional Requirements

Prefix: `HLFR`. Prefixes and files: see [README.md](README.md).
Rules for creating and changing functional requirements: LLPR-00047, LLPR-00012, LLPR-00048 in [low_level_process_requirements.md](low_level_process_requirements.md).
The low-level requirements that refine these are in [low_level_functional_requirements.md](low_level_functional_requirements.md).

## Layout

### HLFR-00001 Main panels
The main window must show the top panel across its full width, with the filtering panel, the analysis panel, the execute panel and the documentation panel below it, from left to right.

### HLFR-00002 Top panel groups
The top panel must show its buttons in three groups: new, save and open in the first, index, envelope filter, criteria table creation and summary table definition in the second, and the MATLAB choice in the third.

## MATLAB

### HLFR-00090 MATLAB choice
The top panel must let the user choose the executable file of the MATLAB that the app uses.

### HLFR-00091 MATLAB kept
The app must keep the chosen MATLAB after it closes.

## Session

### HLFR-00003 New session
The new button must return the app to its empty initial state.

### HLFR-00004 Save session
The save button must save the user's current choices, as file paths, folder paths and ticks, to a session file.

### HLFR-00005 Open session
The open button must restore the choices held in a saved session file.

### HLFR-00006 Unsaved changes
The app must ask for confirmation before an action discards unsaved changes.

### HLFR-00166 Automatic save
The app must save the session automatically when it closes.

### HLFR-00167 Last session
When the app opens, it must ask the user whether to reopen the last session as it was.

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
The index file must be a `.mat` file with a cell matrix that holds the variable names in its first row, the model file names in its first column and the values in the other cells.

### HLFR-00070 Index ranges
The index file must also hold a cell matrix with the minimum and the maximum value of each variable.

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

### HLFR-00026 Configuration breakpoints
The envelope filter creation must let the user set the breakpoints of each configuration variable.

### HLFR-00027 Breakpoint autofill
The envelope filter creation must let the user fill the breakpoints of a configuration variable automatically with its different values in the chosen index.

### HLFR-00028 Flight envelope variables
The envelope filter creation must let the user choose the variables that define the flight envelope.

### HLFR-00029 Configuration combinations
The envelope filter creation must form the aircraft configurations from all the combinations of the breakpoints of the configuration variables.

### HLFR-00030 Configuration menu
The envelope filter creation must let the user choose the configuration to edit from a drop-down menu of all the combinations.

### HLFR-00031 Envelope limits
The envelope filter creation must let the user set, for each configuration, a "greater than or equal to" value and a "less than or equal to" value for each flight envelope variable, as a number, `Inf` or `-Inf`.

### HLFR-00032 Configuration variable change
The envelope filter creation must ask for confirmation before a change of the configuration variables clears the limits.

### HLFR-00033 Pass all
The envelope filter creation must let the user pass all the models of a configuration, which fills its limits with `-Inf` and `Inf`.

### HLFR-00034 Block all
The envelope filter creation must let the user block all the models of a configuration, which fills its limits with `Inf` and `-Inf`.

### HLFR-00035 Row skip
The envelope filter creation must let the user turn off the filter of one flight envelope variable in one configuration.

### HLFR-00036 Limit copy
The envelope filter creation must let the user copy to a configuration the limits of another one.

### HLFR-00037 Rounding
The envelope filter creation must round every limit and configuration value to three decimals.

### HLFR-00038 Rounding notice
The envelope filter creation window must tell the user that values are rounded to three decimals.

### HLFR-00039 Save filter
The envelope filter creation window must let the user save the envelope filter to a file.

### HLFR-00040 Complete limits
The app must save an envelope filter only when every limit of every configuration is filled.

### HLFR-00041 Limit order
The app must save an envelope filter only when each "greater than or equal to" value is lower than its "less than or equal to" value, except for the pair `Inf` and `-Inf` of a blocked configuration.

### HLFR-00042 Envelope filter file
The envelope filter file must be a `.mat` file that holds one cell matrix for each aircraft configuration, named after that configuration.

### HLFR-00043 Envelope table
Each cell matrix of a configuration must hold the flight envelope variables in its first column, the "greater than or equal to" values in its second and the "less than or equal to" values in its third.

### HLFR-00044 Envelope filter file name
The name of an envelope filter file must be `EnvFilter_` followed by the name that the user chooses.

### HLFR-00157 Name of the opened filter
The envelope filter creation window must show the name of its envelope filter file at its top.

## Criteria table creation

### HLFR-00045 Criteria table placeholder
The criteria table creation button must be shown disabled.

## Summary table definition

### HLFR-00158 Definition window
The summary table definition button must open the summary table definition in a separate window.

### HLFR-00159 Variables of the definition
The summary table definition window must let the user choose the flight condition variables of the summary tables from the variables of an index file.

### HLFR-00165 Order of the definition
The summary table definition window must let the user change the order of the chosen variables.

### HLFR-00160 Files of the definition
The summary table definition window must let the user start, open and save a summary table definition.

### HLFR-00161 Definition file
The summary table definition file must be a `.mat` file with a cell matrix that holds the chosen variables.

### HLFR-00162 Definition file name
The name of a summary table definition file must be `SummaryTableDefinition_` followed by the name that the user chooses.

## Filtering panel

### HLFR-00046 Model folder
The filtering panel must let the user choose the folder of the plant linear models.

### HLFR-00047 Model count
The filtering panel must show the number of plant linear models in the chosen folder and all its subfolders.

### HLFR-00048 Index choice
The filtering panel must let the user choose the index file that maps the models of the folder.

### HLFR-00049 Models in the index and the folder
The filtering panel must show the number of models that are in both the chosen index and the chosen folder.

### HLFR-00050 Models missing from the folder
The app must show, in the window that lists the models in both the chosen index and the chosen folder, the number of models that are in the index but not in the folder.

### HLFR-00051 Models missing from the index
The app must show, in the window that lists the models in both the chosen index and the chosen folder, the number of models that are in the folder but not in the index.

### HLFR-00052 Model lists
A click on the number of models in the folder, in both the index and the folder, passing the envelope filter or passing the configuration filter must open a window that lists those models.

### HLFR-00053 Model list paths
The model list window must show each model in one line, as its path relative to the chosen folder or, for a model that isn't in that folder, as its file name.

### HLFR-00054 Model list search
The model list window must let the user search its models by typing, with tolerance for small typing errors.

### HLFR-00071 Copy model name
The model list window must let the user copy the file name of a model.

### HLFR-00055 Envelope filter choice
The filtering panel must let the user choose an envelope filter file to apply to the models.

### HLFR-00056 Envelope check
The envelope filter must pass only the models whose values are within the limits of their aircraft configuration.

### HLFR-00057 Envelope count
The filtering panel must show the number of models in both the chosen folder and the chosen index that pass the envelope filter.

### HLFR-00072 Rejected models
The app must show, in the window that lists the models passing the envelope filter, the models in both the chosen folder and the chosen index that the envelope filter rejects.

### HLFR-00073 Rejection reason
The app must let the user see why the envelope filter rejected a model.

### HLFR-00058 Configuration tick boxes
The filtering panel must show one tick box for each aircraft configuration of the chosen envelope filter.

### HLFR-00059 Configuration filter
The configuration filter must pass only the models whose aircraft configuration is ticked.

### HLFR-00060 Filtered count
The filtering panel must show the number of models in both the chosen folder and the chosen index that pass the envelope filter and the configuration filter.

### HLFR-00061 Order of the numbers
The filtering panel must show the numbers of models in this order: in the folder, in both the folder and the index, passing the envelope filter, and passing the configuration filter.

### HLFR-00062 Filtering names
The filtering panel must show the names of the chosen model folder, index file and envelope filter file.

### HLFR-00074 Open in the file manager
The app must let the user open the folder of a chosen file, or a chosen folder, in the file manager of the operating system.

### HLFR-00156 Click on an envelope filter
A click on the name of a chosen envelope filter or sub-filter must open that filter in the envelope filter creation window.

## Filter set

### HLFR-00063 Add to filter set
The filtering panel must let the user add its current choices to the filter set as one element.

### HLFR-00064 Filter set list
The filtering panel must list the elements of the filter set at its end.

### HLFR-00068 Remove from filter set
The filtering panel must let the user remove elements from the filter set.

### HLFR-00065 Save filter set
The filtering panel must let the user save the filter set to its own file.

### HLFR-00066 Open filter set
The filtering panel must let the user open a saved filter set file.

## Analysis panel

### HLFR-00075 Analysis panel blocks
The analysis panel must show, from top to bottom, one block for the analysis model manager, one for the SISO systems and one for the analysis set.

### HLFR-00076 Manager choice
The analysis panel must let the user choose the `.m` file of an analysis model manager.

### HLFR-00077 Manager name
The analysis panel must show the name of the chosen analysis model manager file.

### HLFR-00078 SISO system list
The analysis panel must list the SISO systems that the chosen analysis model manager offers.

### HLFR-00089 SISO system selection
The analysis panel must let the user select one or more SISO systems of the list.

### HLFR-00079 Analysis list
The analysis panel must list the analyses that are available for all the selected SISO systems.

### HLFR-00080 Broken loop analyses
The analyses available for a broken loop SISO system must be the Bode, Nichols, poles map and pole-zero map analyses.

### HLFR-00081 Command analyses
The analyses available for a command SISO system must be the step input, ramp input, poles map and pole-zero map analyses.

### HLFR-00082 Analysis selection
The analysis panel must let the user select one or more analyses of the list.

## Analysis set

### HLFR-00083 Add to analysis set
The analysis panel must let the user add the selected analyses of the selected SISO systems to the analysis set.

### HLFR-00084 Analysis set list
The analysis panel must list the elements of the analysis set.

### HLFR-00085 Element of the analysis set
Each element of the analysis set must be one analysis of one SISO system of one analysis model manager.

### HLFR-00086 Remove from analysis set
The analysis panel must let the user remove elements from the analysis set.

### HLFR-00087 Save analysis set
The analysis panel must let the user save the analysis set to its own file.

### HLFR-00088 Open analysis set
The analysis panel must let the user open a saved analysis set file.

## Execute panel

### HLFR-00092 Execute panel blocks
The execute panel must show, from top to bottom, one block for the output folder, one for the options and one for the execution batch.

### HLFR-00093 Output folder
The execute panel must let the user choose the folder in which the app saves the results.

### HLFR-00094 DELETED
DELETED

### HLFR-00095 PNG option
The execute panel must let the user choose whether the app saves each analysis plot as a PNG file.

### HLFR-00096 DELETED
DELETED

### HLFR-00097 DELETED
DELETED

### HLFR-00130 Analysis data option
The execute panel must let the user choose whether the app saves the analysis data.

### HLFR-00098 Execution batch
The execute panel must list the cases that the user added.

### HLFR-00108 Add cases
The execute panel must let the user add to the execution batch the cases that the filter set and the analysis set form.

### HLFR-00109 Remove cases
The execute panel must let the user remove cases from the execution batch.

### HLFR-00133 Remove an analysis from a case
The execute panel must let the user remove one analysis from a case of the execution batch.

### HLFR-00131 Disable cases
The execute panel must let the user disable cases of the execution batch without removing them.

### HLFR-00168 Order of the cases
The execute panel must let the user change the order of the cases of the execution batch by dragging them.

### HLFR-00107 Columns of the execution batch
The execution batch must show in separate columns the description of each case, whether its SISO matrix was created and whether its PNG files were created.

### HLFR-00155 Manager of each analysis
The execution batch must show the name of the analysis model manager before the SISO system on the line of each analysis.

### HLFR-00099 State of the cases
The execute panel must show each case with a yellow background while it waits for the execution, a light green one when it is done, a light red one when it failed and a light grey one while it is disabled.

## Execution

### HLFR-00100 Start of the execution
The execute panel must let the user start the execution of the cases with a play button.

### HLFR-00101 Pause of the execution
The execute panel must let the user pause the execution with a pause button.

### HLFR-00102 Execution continued
After a pause, the play button must continue the execution from the point at which it paused.

### HLFR-00103 Cancel of the execution
The execute panel must let the user cancel the execution with a cancel button.

### HLFR-00104 Execution that can't start
When the user clicks the play button while the execution can't start, the app must say why.

### HLFR-00136 Files of earlier executions
When the user clicks the play button while the output folder has files of earlier executions, the app must ask whether to clear them or to keep them.

### HLFR-00137 Files kept for the reuse
While the reuse is ticked, the question about the files of earlier executions must offer to keep only the SISO matrices that will be reused or to keep all the files.

### HLFR-00105 Failed case
When a case fails, the app must go on with the next one.

### HLFR-00132 Disabled cases
The execution must skip the disabled cases.

### HLFR-00106 Choices during the execution
While the execution runs, the app must keep the filter set, the analysis set, the execution batch, the output folder and the options from being changed.

### HLFR-00110 DELETED
DELETED

### HLFR-00111 Files without their option
The execution must save the PNG files and the analysis data only when their options are ticked.

### HLFR-00120 Execution progress
The app must show a progress window while the execution runs.

## SISO matrix

### HLFR-00112 Source of the SISO matrix
The execution must take the SISO matrix of each case from the method `get_siso_models` of its analysis model manager.

### HLFR-00113 Subfolder of a case
The execution must save the files of each case in a subfolder of its own inside the output folder.

### HLFR-00134 Date of the files
The name of each file that the execution creates must end with the date and the time of its creation.

### HLFR-00114 SISO matrix file
The execution must save the SISO matrix of each case in a `.mat` file, as the cell matrix that the method returned.

### HLFR-00115 Information of the SISO matrix
The SISO matrix file must also hold a cell matrix with the model folder, the index file, the envelope filter file, the configuration and the analyses of the case.

### HLFR-00153 Information of the manager
The SISO matrix file must also hold the information that the method `get_siso_models` returns about the analysis model manager and its analysis model.

### HLFR-00119 SISO matrix file name
The name of a SISO matrix file must start with `Siso_Matrix_`.

### HLFR-00116 Reuse of SISO matrices
The execute panel must let the user reuse the SISO matrices that are saved in the subfolders of the output folder.

### HLFR-00117 Matching SISO matrix
The app must reuse a saved SISO matrix only when it matches the case at the level that the user chose.

### HLFR-00135 Most recent SISO matrix
When several saved SISO matrices match a case, the app must reuse the one with the most recent date in its name.

### HLFR-00118 Match levels
The execute panel must let the user choose the level of the match: high, medium or low.

## Results of the analyses

### HLFR-00121 Analyses run
The execution must run the analyses of each case for every linear model of its SISO matrix.

### HLFR-00122 Partial KPI matrix
The execution must save a partial KPI matrix for each SISO matrix in a `.mat` file.

### HLFR-00123 Cells of the partial KPI matrix
The partial KPI matrix must have the linear models in its first column, each SISO system name followed by the analysis name in its first row and the KPIs in the other cells.

### HLFR-00138 Subindex
The file of the partial KPI matrix must also hold a cell matrix named `subindex`, in the format of the index, with only the linear models that the execution analysed.

### HLFR-00154 Information in the partial KPI matrix
The file of the partial KPI matrix must also hold the information of its SISO matrix file.

### HLFR-00124 Margin KPIs
The KPIs of the Bode and Nichols analyses of a broken loop SISO system must be the lowest gain margin, the lowest phase margin, their frequencies and whether the curve enters the safe margins diamond.

### HLFR-00125 Step KPIs
The KPIs of the step input analysis must be the overshoot in percent, the time to double and the rise time.

### HLFR-00126 Safe margins diamond
The safe margins diamond must have its corners 6 dB above and below the critical point and 45 deg to each side of it.

### HLFR-00127 Look of the plots
The plots of the analyses must look like those of MATLAB.

### HLFR-00128 Plot of an analysis
Each plot must show one analysis of one SISO system with the curves of all the linear models of the case.

### HLFR-00129 Analysis data file
The execution must save the time and frequency responses of each SISO matrix in a `.mat` file that pitangas_plot can open.

## Documentation panel

### HLFR-00139 Documentation panel blocks
The documentation panel must show, from top to bottom, one block for the results folder, one for the documents, one for the summary table and one for the generation.

### HLFR-00140 Results folder
The documentation panel must let the user choose the folder from which the app reads the results.

### HLFR-00141 Format of the documents
The documentation panel must let the user choose either PDF or Word as the format of the documents.

### HLFR-00142 Summary table option
The documentation panel must let the user choose whether the app creates the summary tables.

### HLFR-00143 Sub-filter
The documentation panel must let the user choose an envelope filter file as the sub-filter of the summary tables.

### HLFR-00144 Models of the summary tables
The summary tables must hold only the linear models of the subindex that pass the sub-filter.

### HLFR-00163 Definition choice
The documentation panel must let the user choose the definition file of the summary tables.

## Generation of the documentation

### HLFR-00145 Control of the generation
The documentation panel must let the user start and cancel the generation of the documentation.

### HLFR-00146 Generation progress
The app must show a progress window with the number of cases already documented while it generates the documentation.

### HLFR-00147 Buttons of the generation progress
The progress window of the documentation must let the user cancel the generation.

### HLFR-00148 One document for each manager
The app must create one document for each analysis model manager that has results in the chosen folder.

### HLFR-00149 Sections of a document
Each document must have one section for each case, with the plots of its analyses.

### HLFR-00150 Navigation of a document
The navigation panel of the PDF reader and of Word must list the sections of the document.

### HLFR-00151 Introduction of a document
Each document must start with an introduction that has the version of plat and the origin of the results.

### HLFR-00152 Summary table files
The app must create one summary table file for each analysis model manager, with one tab for each case.

### HLFR-00164 Columns of a summary table
The columns of a summary table must be the name of the linear model, the variables of its definition and the KPIs of each SISO system, in this order.

## Last folders

### HLFR-00069 Last folders
The app must start each file or folder dialog in the last folder used in the same operation, also after the app is closed and opened again.

## Errors

### HLFR-00067 Problem messages
The app must tell the user which file caused a problem and why.
