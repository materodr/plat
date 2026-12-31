# High-Level Functional Requirements

Prefix: `HLFR`. Prefixes and files: see [README.md](README.md).
Rules for creating and changing functional requirements: LLPR-00047, LLPR-00012, LLPR-00048 in [low_level_process_requirements.md](low_level_process_requirements.md).
The low-level requirements that refine these are in [low_level_functional_requirements.md](low_level_functional_requirements.md).

## Layout

### HLFR-00001 Main panels
The main window must show the top panel across its full width, with the filtering panel, the analysis panel, the execute panel and the documentation panel below it, from left to right.

### HLFR-00002 Top panel groups
The top panel must show its buttons in four groups: new, save and open in the first, index, envelope filter, summary table definition and custom analysis and criteria definition in the second, the play, pause and cancel of the full run and the MATLAB choice in the third, and the information in the fourth.

### HLFR-00225 Author and version
The top panel must show at its right end the text "Designed by Mateus Rodrigues" with the version number of the app below it.

### HLFR-00226 Information
The top panel must have an information button that opens a window with the contact of the author, the terms of use and the use of the command line.

### HLFR-00249 Name in the title bar
The title bar of the main window must show the name "Plat" at its left end, on macOS to the right of the window buttons.

### HLFR-00250 Session in the title bar
While the session has a name, the title bar of the main window must show "Plat - " followed by that name.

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
When the app opens, it must reopen the last session as it was.

### HLFR-00244 Recent sessions
The open button of the top panel must let the user open, from a drop-down list, one of the sessions that were last opened or saved.

### HLFR-00245 Number of recent sessions
The list of recent sessions must show at most 10 sessions, the most recent first.

### HLFR-00246 Recent sessions kept
The app must keep the list of recent sessions after it closes.

### HLFR-00247 Missing recent sessions
The list of recent sessions must leave out the sessions whose files the app can't find.

### HLFR-00248 Clear the recent sessions
The list of recent sessions must let the user empty it.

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
The envelope filter button must open the envelope filter window.

### HLFR-00020 New filter
The envelope filter window must let the user start an empty envelope filter.

### HLFR-00021 Open filter
The envelope filter window must let the user open a saved envelope filter file.

### HLFR-00022 Opened filter contents
The envelope filter window must fill the configuration variable list, the flight envelope variable list, the configuration menu and the limits table from the envelope filter file that the user opens.

### HLFR-00023 Opened filter editing
The envelope filter window must let the user edit an opened envelope filter.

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
The envelope filter window must tell the user that values are rounded to three decimals.

### HLFR-00039 Save filter
The envelope filter window must let the user save the envelope filter to a file.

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
The envelope filter window must show the name of its envelope filter file at its top.

### HLFR-00045 DELETED
DELETED

## Envelope images

### HLFR-00257 Tabs of the window
The envelope filter window must have one tab for the filter creation and one for the envelope images.

### HLFR-00258 Envelope images
The envelope images tab must let the user choose up to two images for each aircraft configuration.

### HLFR-00259 Variables of an image
The envelope images tab must let the user choose, from the variables of the chosen index, the variable of the x-axis and that of the y-axis of each image.

### HLFR-00260 Lines of the images
The envelope images tab must show one line for each aircraft configuration, with the name and the two variables of each of its images.

### HLFR-00261 Preview of the images
The envelope images tab must let the user preview the images of an aircraft configuration with one point for each linear model, at the values that the model has in the chosen index.

### HLFR-00262 Images in the filter file
The envelope filter file must also hold the envelope images, with their variables and their scales.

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

## Custom analysis and criteria definition

### HLFR-00169 Custom analysis and criteria window
The custom analysis and criteria button must open the custom analysis and criteria definition in a separate window.

### HLFR-00170 Analyses that can be customized
The custom analysis and criteria definition window must let the user create custom analyses from the Bode, poles map and pole-zero map analyses.

### HLFR-00171 Frequency range of a custom analysis
The custom analysis and criteria definition window must let the user set the smallest and the largest frequency of each custom analysis.

### HLFR-00172 Name of a custom analysis
The name of a custom analysis must be the name of its original analysis followed by the text that the user writes.

### HLFR-00173 Files of the custom analyses
The custom analysis and criteria definition window must let the user start, open and save a custom analysis and criteria file.

### HLFR-00174 Custom analysis and criteria file
The custom analysis and criteria file must be a `.mat` file with a cell matrix that holds the name, the original analysis and the frequency range of each custom analysis.

### HLFR-00175 Custom analysis and criteria file name
The name of a custom analysis and criteria file must be `CustomAnalysisAndCriteria_` followed by the name that the user chooses.

### HLFR-00185 Tabs of the window
The custom analysis and criteria definition window must have one tab for the custom analyses and one for the criteria definition.

### HLFR-00186 Criteria in the file
The custom analysis and criteria file must also hold a cell matrix with the criteria.

## Criteria definition

### HLFR-00187 Analyses with criteria
The criteria definition tab must let the user add criteria for the Bode, Nichols, step input, poles map and pole-zero map analyses and for the custom analyses of the same file.

### HLFR-00188 KPIs with criteria
The KPIs with criteria must be the gain and phase margins of the Bode and Nichols analyses, the lowest damping of the maps, and the overshoot, the undershoot and the rise time of the step input.

### HLFR-00189 Tables of the criteria
The criteria definition tab must show the margins and the damping in a "Greater is better" table and the step input KPIs in a "Lower is better" table.

### HLFR-00190 Values of the criteria
The criteria definition tab must let the user set the satisfactory and the unacceptable value of each KPI.

### HLFR-00191 NaN and infinite values
The criteria definition tab must let the user choose, for each KPI, whether a NaN and an infinite value are satisfactory, acceptable or unacceptable.

### HLFR-00203 Skipped criteria
The criteria definition tab must let the user skip the criteria of each KPI with a tick box.

### HLFR-00192 Shared criteria
The two analyses of each of these pairs must share their criteria: Bode and Nichols, and the two maps.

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
A click on the name of a chosen envelope filter or sub-filter must open that filter in the envelope filter window.

## Filter set

### HLFR-00063 Add to filter set
The filtering panel must let the user add its current choices to the filter set as one element.

### HLFR-00064 Filter set list
The filtering panel must list the elements of the filter set at its end.

### HLFR-00206 Order of the filter set
The filtering panel must let the user change the order of the elements of the filter set by dragging them.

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

### HLFR-00176 Custom analysis choice
The analysis panel must let the user choose a custom analysis and criteria file directly below the analysis model manager.

### HLFR-00177 Click on a custom analysis and criteria file
A click on the name of the chosen custom analysis and criteria file must open it in the custom analysis and criteria definition window.

### HLFR-00078 SISO system list
The analysis panel must list the SISO systems that the chosen analysis model manager offers.

### HLFR-00089 SISO system selection
The analysis panel must let the user select one or more SISO systems of the list.

### HLFR-00079 Analysis list
The analysis panel must list the analyses that are available for all the selected SISO systems.

### HLFR-00080 Broken loop analyses
The analyses available for a broken loop SISO system must be the Bode, Nichols, poles map and pole-zero map analyses and the custom analyses made from them.

### HLFR-00081 Command analyses
The analyses available for a command SISO system must be the step input, ramp input, poles map and pole-zero map analyses and the custom analyses made from them.

### HLFR-00082 Analysis selection
The analysis panel must let the user select one or more analyses of the list.

## Analysis set

### HLFR-00083 Add to analysis set
The analysis panel must let the user add the selected analyses of the selected SISO systems to the analysis set.

### HLFR-00084 Analysis set list
The analysis panel must list the elements of the analysis set.

### HLFR-00085 Element of the analysis set
Each element of the analysis set must be one analysis of one SISO system of one analysis model manager.

### HLFR-00205 One manager in the analysis set
The analysis set must hold the analyses of only one analysis model manager.

### HLFR-00212 Change of the manager
Before the choice of another analysis model manager empties the analysis set, the app must warn the user.

### HLFR-00207 Order of the analysis set
The analysis panel must let the user change the order of the elements of the analysis set by dragging them.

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

### HLFR-00181 Save execution batch
The execute panel must let the user save the execution batch to its own file.

### HLFR-00182 Open execution batch
The execute panel must let the user open a saved execution batch file.

### HLFR-00183 Execution batch file
The execution batch file must be a `.mat` file with a cell matrix that holds the cases of the execution batch.

### HLFR-00184 Execution batch file name
The name of an execution batch file must be `ExecutionBatch_` followed by the name that the user chooses.

### HLFR-00107 Columns of the execution batch
The execution batch must show in separate columns the description of each case, whether its SISO matrix was created and whether its PNG files were created.

### HLFR-00155 Manager of each case
The execution batch must show on the line of each case the names of its analysis model manager, its envelope filter and its aircraft configuration, in this order.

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

### HLFR-00208 Percentage of the execution
The progress window must show the percentage of the whole execution, in which the SISO matrices and the analyses count for half each, except as in HLFR-00228.

## SISO matrix

### HLFR-00112 Source of the SISO matrix
The execution must take the SISO matrix of each case from the method `get_siso_models` of its analysis model manager.

### HLFR-00113 Subfolder of a case
The execution must save the files of each case in a subfolder of its own inside the output folder.

### HLFR-00216 Name of the subfolder
The subfolder of a case must have the name that the line of the case shows.

### HLFR-00134 Date of the files
The name of each file that the execution creates must end with the date and the time of its creation.

### HLFR-00114 SISO matrix file
The execution must save the SISO matrix of each case in a `.mat` file, as the cell matrix that the method returned.

### HLFR-00115 Information of the SISO matrix
The SISO matrix file must also hold a cell matrix with the model folder, the index file, the envelope filter file, the configuration and the analyses of the case.

### HLFR-00153 Information of the manager
The SISO matrix file must also hold the information that the method `get_siso_models` returns about the analysis model manager and its analysis model.

### HLFR-00213 Subindex of the SISO matrix
The SISO matrix file must also hold a cell matrix named `subindex`, in the format of the index, with its linear models.

### HLFR-00119 SISO matrix file name
The name of a SISO matrix file must start with `Siso_Matrix_`.

### HLFR-00116 Reuse of SISO matrices
The execute panel must let the user reuse the SISO matrices that are saved in the subfolders of the output folder.

### HLFR-00117 Matching SISO matrix
The app must reuse a saved SISO matrix only when it meets all these criteria:
1. it is in a subfolder with the name of the case;
2. it has the model folder and the analysis model manager of the case;
3. it has every SISO system that the case needs;
4. it has every linear model that passes the filters now, with the same trim values;
5. it has a subindex.

Note: When several match, the most recent one is used (HLFR-00135). When something may have changed since it was created, the app asks first (HLFR-00214).

### HLFR-00135 Most recent SISO matrix
When several saved SISO matrices match a case, the app must reuse the one with the most recent date in its name.

### HLFR-00118 DELETED
DELETED

### HLFR-00214 Versions of a reused SISO matrix
Before the execution reuses a SISO matrix whose analysis model manager, analysis model or linear models may have changed, the app must ask the user whether to reuse it or to create it again.

Note: The manager or its analysis model may have changed when its revision in Git or SVN is different from the one saved with the SISO matrix, when the saved or the current revision is marked as modified (the file has changes that aren't committed), when its file is in neither Git nor SVN, or when the manager has no method `get_information`. A linear model may have changed when its file was written after the SISO matrix was created. When the trim values of a linear model changed, the SISO matrix isn't reused at all (HLFR-00117).

### HLFR-00215 Current versions
The app must take the current versions of an analysis model manager and of its analysis model from the method `get_information` of the manager.

## Results of the analyses

### HLFR-00121 Analyses run
The execution must run the analyses of each case for every linear model that passes its filters.

### HLFR-00122 Partial KPI matrix
The execution must save a partial KPI matrix for each SISO matrix in a `.mat` file.

### HLFR-00123 Cells of the partial KPI matrix
The partial KPI matrix must have the linear models in its first column, each SISO system name followed by the analysis name in its first row and the KPIs in the other cells.

### HLFR-00138 Subindex
The file of the partial KPI matrix must also hold a cell matrix named `subindex`, in the format of the index, with only the linear models that the execution analysed.

### HLFR-00154 Information in the partial KPI matrix
The file of the partial KPI matrix must also hold the information of its SISO matrix file.

### HLFR-00255 Criteria in the results
The file of the partial KPI matrix must also hold the criteria that the execution used.

### HLFR-00124 Margin KPIs
The KPIs of the Bode and Nichols analyses of a broken loop SISO system must be the lowest gain margin, the lowest phase margin, their frequencies and the diamond crossing.

### HLFR-00238 Diamond crossing
The diamond crossing must say whether the curve crosses no diamond, only the orange one or the red one of HLFR-00233.

### HLFR-00125 Step KPIs
The KPIs of the step input analysis must be the overshoot and the undershoot in percent and the rise time.

### HLFR-00180 Pole KPIs
The KPIs of the poles map and pole-zero map analyses must be the position of the pole with the lowest damping, its damping, its frequency and its time to double.

### HLFR-00178 Plot of a custom analysis
The plot of a custom analysis must show its whole frequency range and nothing outside it.

### HLFR-00179 KPIs of a custom analysis
The KPIs of a custom analysis must come only from its frequency range.

Note: For example, a pole-zero map from 0 to 5 rad/s neither shows a pole at 20 rad/s nor has it in its KPIs, even when the damping of that pole is lower than those of the poles inside the range.

### HLFR-00193 Results of a KPI
The app must classify a KPI as satisfactory when it reaches its satisfactory value, as unacceptable when it is worse than its unacceptable value and as acceptable in the other cases, except as in HLFR-00191 and HLFR-00201.

### HLFR-00201 Unstable closed loop
The app must classify the gain and phase margins of a SISO system whose closed loop is unstable as unacceptable, even when the margins are good.

Note: The Bode and Nichols curves of such a system are therefore red when these analyses have criteria (HLFR-00194, HLFR-00195).

### HLFR-00202 Sign of a margin
The app must classify a gain or phase margin by its size, without its sign.

Note: For example, a gain margin of -8 dB is as good as one of 8 dB.

### HLFR-00239 Results of the diamond crossing
The app must classify the diamond crossing as satisfactory without a crossing, as acceptable for the orange diamond and as unacceptable for the red one.

### HLFR-00240 Weight of the diamond crossing
The diamond crossing must count for the colors of the curves and of the names of the linear models.

### HLFR-00194 Colors of the results
The app must show satisfactory results in green, acceptable ones in yellow and unacceptable ones in red.

### HLFR-00195 Colors of the curves
The curve of each linear model in a plot must have the color of the worst result among the KPIs with criteria of that analysis.

### HLFR-00204 Results without the skipped criteria
The app must leave the skipped criteria out of the colors of the curves, of the KPIs and of the names of the linear models.

### HLFR-00126 Safe margins diamond
The safe margins diamond must have its corners 6 dB above and below the critical point and 45 deg to each side of it.

### HLFR-00127 Look of the plots
The plots of the analyses must look like those of MATLAB, except as in HLFR-00195 and HLFR-00232 to HLFR-00237.

### HLFR-00232 Curves without criteria
The curves of an analysis without criteria must be blue.

### HLFR-00233 Diamonds of the criteria
The Nichols plot of an analysis with criteria must show an orange diamond with the satisfactory margins and, inside it, a red one with the unacceptable margins.

### HLFR-00237 Background of the Nichols plot
The background of a Nichols plot with criteria must be light red inside the red diamond and light orange between the two diamonds.

### HLFR-00234 Phase of the Nichols plot
The Nichols plot must show the phase wrapped between -360 and 0 deg, with only one critical point.

### HLFR-00235 Background of the maps
The background of a map with criteria must show in light green, yellow and red where the damping is satisfactory, acceptable and unacceptable, only inside the frequency range of the analysis.

### HLFR-00236 Background of the step input
The background of a step input plot with criteria must show in light green, yellow and red where the overshoot and the undershoot are satisfactory, acceptable and unacceptable.

### HLFR-00254 Criteria above a plot
Each plot with criteria must show above it the satisfactory, acceptable and unacceptable values of its KPIs, in the colors of the results.

### HLFR-00268 Definition of a custom analysis above a plot
Each plot of a custom analysis must show above it, below the criteria, what the user specified for that analysis.

### HLFR-00269 Unstable closed loop above a plot
The criteria above each Bode and Nichols plot must say that an unstable closed loop is unacceptable.

### HLFR-00128 Plot of an analysis
Each plot must show one analysis of one SISO system with the curves of all the linear models of the case.

### HLFR-00129 Analysis data file
The execution must save the time and frequency responses of each SISO matrix in a `.mat` file that pitangas_plot can open.

## Documentation panel

### HLFR-00139 Documentation panel blocks
The documentation panel must show, from top to bottom, one block for the results folder, one for the documents, one for the summary table and one for the generation.

### HLFR-00140 Results folder
The documentation panel must let the user choose the folder from which the app reads the results.

### HLFR-00196 Criteria of the documentation
The documentation panel must let the user choose a custom analysis and criteria file directly below the results folder.

### HLFR-00141 Format of the documents
The documentation panel must let the user choose PDF, Word or both as the formats of the documents.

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
The app must show a progress window with the number of cases already documented while it generates the documentation, except as in HLFR-00224.

### HLFR-00147 Buttons of the generation progress
The progress window of the documentation must let the user cancel the generation.

### HLFR-00148 One document for each manager
The app must create one document in each chosen format for each analysis model manager that has results in the chosen folder.

### HLFR-00256 Look of the documents
The PDF and Word documents must have the same contents and the same look.

### HLFR-00149 Sections of a document
Each document must have one section for each case, with the plots of its analyses.

### HLFR-00217 Plots of a document
The app must create a document only from the PNG files that the execution saved, with none of them missing.

### HLFR-00231 Width of the plots
Each plot of an analysis and each envelope image in a document must take 90% of the width of the page.

### HLFR-00263 Envelope images of a case
The section of each case whose envelope filter has images for its configuration must start with those images, each on a page of its own, with one point for each linear model that the execution analysed.

### HLFR-00264 Files of the envelope images
The execution must save the envelope images of each case, with their points, as PNG files.

### HLFR-00251 Linear models that did not pass
Below each plot with criteria, a document must list the acceptable linear models and the unacceptable ones, in two separate lists.

### HLFR-00252 Criteria that were not met
Each linear model in the lists of HLFR-00251 must have after its name each criterion that it did not meet, with its value.

### HLFR-00253 Linear models of the cases
After the sections of the cases, each document must have one section for each case with the names of all its linear models.

### HLFR-00150 Navigation of a document
The navigation panel of the PDF reader and of Word must list the sections of the document.

### HLFR-00151 Introduction of a document
Each document must start with an introduction that has the version of plat and the origin of the results.

### HLFR-00152 Summary table files
The app must create one summary table file for each analysis model manager, with one tab for each case besides those of HLFR-00199 and HLFR-00265.

### HLFR-00265 Envelope images in a summary table file
Each summary table file must have a tab named `envelope_images` with the envelope images of all its cases, the images of each case side by side below its name.

### HLFR-00241 Names of the sections and tabs
The sections of a document and the tabs of a summary table file must have the names of the envelope filter and of the aircraft configuration of their cases.

### HLFR-00218 Missing partial KPI matrices
The app must create a summary table file only when all its cases have their partial KPI matrices.

### HLFR-00219 Warning about missing results
When PNG files or partial KPI matrices are missing, the app must name their cases and ask the user to run the execution again.

### HLFR-00267 Criteria that changed after the execution
When the criteria of the documentation are different from those of the plots, the app must warn the user and, if the user proceeds, create only the summary tables.

### HLFR-00164 Columns of a summary table
The columns of a summary table must be the name of the linear model, the variables of its definition and the KPIs of each SISO system, in this order.

### HLFR-00197 Colors of the KPIs in a summary table
Each KPI in a summary table must have the color of its own result.

### HLFR-00198 Colors of the linear models
The name of each linear model in a summary table must have the color of the worst result among all its KPIs with criteria.

### HLFR-00199 Information of a summary table file
Each summary table file must also have a tab with the information of the introduction of the documents.

### HLFR-00266 Look of the introduction of a summary table file
The introduction of a summary table file must have the same tables, with the same look, as the introduction of the documents.

### HLFR-00200 Explanation of the criteria
The introduction of the documents and the tab of HLFR-00199 must explain the criteria and the colors of each analysis.

### HLFR-00210 Open a created document
A click on the name of a file that the generation created must open that file.

### HLFR-00211 Folder of a created document
A click with the right mouse button on the name of a file that the generation created must open a menu with an option that opens its folder.

## Full run

### HLFR-00220 Full run
The play button of the top panel must run the execution and, after it, the generation of the documentation.

### HLFR-00221 Pause of the full run
The pause button of the top panel must do the same as that of the execute panel.

### HLFR-00222 Cancel of the full run
The cancel button of the top panel must cancel the step of the full run that is running and the steps after it.

### HLFR-00223 Folder of the full run
When neither the output folder nor the results folder is chosen, the full run must use for both a new folder on the desktop, with the name of the session, the date and the time.

### HLFR-00224 Progress of the full run
The progress window of the full run must show one bar for the SISO matrices, one for the analyses and one for the documentation, each by number of linear models.

### HLFR-00228 Percentage of the full run
The percentage at the top of the progress window of the full run must be the mean of those of its three bars.

## Files in use

### HLFR-00242 Files in use in the windows
The envelope filter, summary table definition and custom analysis and criteria buttons of the top panel must open their windows with the file that the panels use or, without one, empty.

### HLFR-00243 Choice between two files
When two panels use different files for the same window, the app must ask the user which one to open.

## Window in use

### HLFR-00209 Window in use
After the user saves or opens a file in a creation or definition window, the app must keep the focus on that window.

## Last folders

### HLFR-00069 Last folders
The app must start each file or folder dialog in the last folder used in the same operation, also after the app is closed and opened again.

## Speed of the dialogs

### HLFR-00227 Speed of the dialogs
Each file or folder dialog must open at most 0.65 seconds after the click, also the first time.

Note: As in pitangas_plot, the very first start after an installation doesn't count.

## Icon and splash screen

### HLFR-00229 Icon
The app must have an icon of its own in its windows, in its file and in the Dock or the taskbar.

### HLFR-00230 Splash screen
While the app starts, it must show a splash screen.

## Errors

### HLFR-00067 Problem messages
The app must tell the user which file caused a problem and why.
