%EXAMPLE_VS_ANALYSIS Take SISO models from the vertical speed analysis model.
%
% Run it whole, or one section at a time with Run Section. It uses the plant
% linear models of the folder create_linear_models/linear_models, which
% linearization_batch creates.

%% Create the manager
here = fileparts(which('vs_analysis_model_manager'));
assert(~isempty(here),'Make the model_manager folder the current folder first.');
manager = vs_analysis_model_manager;

%% See the names and the types of the available SISO models
names = manager.get_siso_model_names();
disp(names)

%% Choose the plant linear models, with their full paths
folder = fullfile(fileparts(here),'create_linear_models','linear_models');
files  = dir(fullfile(folder,'plm_gtm_lc1_flap0_*_alt2000ft_*.mat'));
assert(~isempty(files),'There are no linear models in %s.',folder);
plant_files = fullfile({files.folder},{files.name});

%% Choose the SISO models
siso_names = {'BL_at_elevator','BL_at_integrator','vs_cmd_to_vs_fts','vs_cmd_to_load_factor_g'};
% siso_names = names(:,1);                               % all of them
% siso_names = names(strcmp(names(:,2),'broken loop'),1);   % one type

%% Get the matrix: one row for each plant, one column for each SISO model
models = manager.get_siso_models(plant_files,siso_names);
disp(models)

%% Take one SISO model out of the matrix
% By position: row 1 and column 1 have the names, so the models start at 2
one_model = models{2,2};
% By name
row    = strcmp(models(:,1),files(1).name);
column = strcmp(models(1,:),'vs_cmd_to_vs_fts');
response = models{row,column};

%% Plot them
figure('Name','Broken loop at the elevator, first plant');
margin(one_model); grid on;

figure('Name','Broken loop at the elevator, all the plants');
options = nicholsoptions;
options.PhaseMatching      = 'on';    % the curves of all the plants side by side,
options.PhaseMatchingFreq  = 3;       % with the phase near -180 deg at 3 rad/s
options.PhaseMatchingValue = -180;
options.XLim = [-360 0];
options.YLim = [-40 40];
options.Grid = 'on';
nichols(models{2:end,strcmp(models(1,:),'BL_at_elevator')},options);
legend(models(2:end,1),'Interpreter','none','Location','southoutside');

figure('Name','Vertical speed command to vertical speed, first plant');
step(response,20); grid on;
