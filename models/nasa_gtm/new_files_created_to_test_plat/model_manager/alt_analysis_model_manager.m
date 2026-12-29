classdef alt_analysis_model_manager
%ALT_ANALYSIS_MODEL_MANAGER SISO models of the altitude analysis model.
%
% The analysis model, alt_analysis_model.slx, has a longitudinal plant linear
% model with an altitude controller, whose command goes to the vertical speed
% controller of vs_analysis_model.slx. This class puts plant linear models in it and takes SISO state-space models from it, of two types:
%   'broken loop' - open loop with the loop broken at one point and the others
%                   closed. Its sign is that of a negative feedback, 1 + L, so
%                   the critical point is -1.
%   'command'     - closed loop from the altitude command, in ft, to one output.
%                   The name ends with the unit of the output: ft is ft, fts is
%                   ft/s, deg is deg, degs is deg/s, g is g and pct is %.
%
% Example:
%   manager = alt_analysis_model_manager;
%   names   = manager.get_siso_model_names();
%   models  = manager.get_siso_models({'/folder/plm_a.mat','/folder/plm_b.mat'}, ...
%                 {'BL_at_elevator','alt_cmd_to_alt_ft'});
%   margin(models{2,2})      % broken loop at the elevator of plm_a.mat
%
% Needs Simulink, Control System Toolbox and Simulink Control Design.

    properties (Constant, Access = private)
        MODEL = 'alt_analysis_model'

        % Names of the broken loops and the blocks whose outputs are broken
        BROKEN_LOOPS = { ...
            'BL_at_alt_sensor', 'Altitude sensor'
            'BL_at_vs_sensor',  'Vertical speed sensor'
            'BL_at_elevator',   'Elevator actuator'
            'BL_at_integrator', 'PID controller/Integrator'}

        % Inputs of sys_long, in the order of the plant block
        PLANT_INPUTS = {'Elevator','L Spoiler','R Spoiler','L Throttle','R Throttle'}

        % Outputs of sys_long, in the order of the plant block, and the names of
        % their signals in the analysis model, which end with their units
        PLANT_OUTPUTS = { ...
            'Vtot',           'speed_fts'
            'alpha',          'alpha_deg'
            'q',              'pitch_rate_degs'
            'theta',          'theta_deg'
            'nz',             'load_factor_g'
            'ElevLOB_pos',    'ElevLOB_pos_deg'
            'ElevLIB_pos',    'ElevLIB_pos_deg'
            'ElevROB_pos',    'ElevROB_pos_deg'
            'ElevRIB_pos',    'ElevRIB_pos_deg'
            'SpoilerLIB_pos', 'SpoilerLIB_pos_deg'
            'SpoilerLOB_pos', 'SpoilerLOB_pos_deg'
            'SpoilerRIB_pos', 'SpoilerRIB_pos_deg'
            'SpoilerROB_pos', 'SpoilerROB_pos_deg'
            'ThrottleL_pos',  'ThrottleL_pos_pct'
            'ThrottleR_pos',  'ThrottleR_pos_pct'}
    end

    methods
        function names = get_siso_model_names(manager)
        %GET_SISO_MODEL_NAMES Names and types of the available SISO models.
        %
        %   names = manager.get_siso_model_names()
        %
        % Output:
        %   names - cell matrix with one row for each SISO model: column 1 has
        %           its name and column 2 its type, 'broken loop' or 'command'
            broken_loops = manager.BROKEN_LOOPS(:,1);
            commands = strcat('alt_cmd_to_', ...
                [{'alt_ft'; 'vs_fts'}; manager.PLANT_OUTPUTS(:,2)]);
            names = [broken_loops repmat({'broken loop'},numel(broken_loops),1)
                     commands     repmat({'command'},numel(commands),1)];
        end

        function information = get_information(manager)
        %GET_INFORMATION Names and versions of this class and its model.
        %
        %   information = manager.get_information()
        %
        % Output:
        %   information - cell matrix with a name in column 1 and a text in
        %            column 2, as version_information gives them. plat compares
        %            it with that of a saved SISO matrix before it reuses it.
            here = fileparts(mfilename('fullpath'));
            information = [
                version_information('analysis model manager', ...
                    fullfile(here,[mfilename '.m']))
                version_information('analysis model', ...
                    fullfile(here,[manager.MODEL '.slx']))];
        end

        function [models,information] = get_siso_models(manager,plant_files,siso_names)
        %GET_SISO_MODELS SISO models of a list of plant linear models.
        %
        %   [models,information] = manager.get_siso_models(plant_files,siso_names)
        %
        % Inputs:
        %   plant_files - cell with the full paths of the plant linear models
        %   siso_names  - cell with names given by get_siso_model_names
        %
        % Outputs:
        %   models - cell matrix. The first row has the names of the SISO
        %            models, the first column the file names of the plants, and
        %            the other cells the state-space models.
        %   information - the output of get_information
        %
        % Each plant is loaded only once: all its SISO models are taken before
        % the next plant. The analysis model is left as it was.
            plant_files = cellstr(plant_files);
            siso_names  = cellstr(siso_names);
            available = manager.get_siso_model_names();
            unknown = setdiff(siso_names,available(:,1));
            if ~isempty(unknown)
                error('alt_analysis_model_manager:unknownName', ...
                    'There is no SISO model called %s.',strjoin(unknown(:).',', '));
            end

            models = cell(numel(plant_files)+1,numel(siso_names)+1);
            information = manager.get_information();
            models{1,1} = 'model';
            models(1,2:end) = siso_names;
            restore = manager.open_model(); %#ok<NASGU> runs when it is cleared
            linearizer = [];
            for row = 1:numel(plant_files)
                [~,name,extension] = fileparts(plant_files{row});
                models{row+1,1} = [name extension];
                manager.set_plant(plant_files{row});
                if isempty(linearizer)
                    linearizer = manager.create_linearizer();
                else
                    refresh(linearizer);
                end
                for column = 1:numel(siso_names)
                    models{row+1,column+1} = ...
                        manager.take_siso_model(linearizer,siso_names{column});
                end
            end
        end
    end

    methods (Access = private)
        function restore = open_model(manager)
        % Load the analysis model. When restore is cleared, the model is closed
        % or, if it was already open, gets its plant back. The files that
        % Simulink generates go to a temporary folder in the meantime.
            was_open  = bdIsLoaded(manager.MODEL);
            variables = {};
            dirty     = 'off';
            if was_open
                workspace = get_param(manager.MODEL,'ModelWorkspace');
                dirty     = get_param(manager.MODEL,'Dirty');
                variables = {'plant_A','plant_B','plant_C','plant_D','vs_gains'};
                variables(2,:) = cellfun(@(name) getVariable(workspace,name), ...
                    variables,'UniformOutput',false);
            end
            folders = Simulink.fileGenControl('getConfig');
            if strcmp(folders.CacheFolder,pwd)
                folders = [];   % not set: Simulink uses the current folder
            end
            temporary = tempname;
            mkdir(temporary);
            restore = onCleanup(@() close_model( ...
                manager.MODEL,was_open,variables,dirty,folders,temporary));
            Simulink.fileGenControl('set','CacheFolder',temporary, ...
                'CodeGenFolder',temporary);
            if ~was_open
                here = fileparts(mfilename('fullpath'));
                load_system(fullfile(here,[manager.MODEL '.slx']));
            end
        end

        function set_plant(manager,plant_file)
        % Put a plant linear model in the analysis model.
            if ~isfile(plant_file)
                error('alt_analysis_model_manager:noFile', ...
                    'The plant linear model %s does not exist.',plant_file);
            end
            data = load(plant_file,'-mat');
            if ~all(isfield(data,{'sys_long','y_trim'}))
                error('alt_analysis_model_manager:wrongPlant', ...
                    '%s does not have sys_long and y_trim.',plant_file);
            end
            outputs = manager.PLANT_OUTPUTS(:,1);
            missing = [setdiff(manager.PLANT_INPUTS(:),data.sys_long.InputName)
                       setdiff(outputs,data.sys_long.OutputName)];
            if ~isempty(missing)
                error('alt_analysis_model_manager:wrongPlant',['The sys_long of %s ' ...
                    'does not have %s. Create it again with linearization_batch.'], ...
                    plant_file,strjoin(missing.',', '));
            end
            plant = data.sys_long(outputs,manager.PLANT_INPUTS);

            % Vertical speed = Vtot*sin(theta - alpha), linear at the trim
            trim  = @(name) data.y_trim{strcmp(data.y_trim(:,1),name),2};
            speed = hypot(trim('u'),trim('w'));
            path_angle = trim('theta') - atan2(trim('w'),trim('u'));
            vs_gains = [sin(path_angle) speed*cos(path_angle)*[-1 1]];

            workspace = get_param(manager.MODEL,'ModelWorkspace');
            assignin(workspace,'plant_A',plant.A);
            assignin(workspace,'plant_B',plant.B);
            assignin(workspace,'plant_C',plant.C);
            assignin(workspace,'plant_D',plant.D);
            assignin(workspace,'vs_gains',vs_gains);   % of Vtot, alpha and theta
        end

        function linearizer = create_linearizer(manager)
        % Linearizer with the points where the SISO models start and end.
            blocks  = strcat([manager.MODEL '/'],manager.BROKEN_LOOPS(:,2));
            outputs = [{'alt_ft'; 'vs_fts'}; manager.PLANT_OUTPUTS(:,2)];
            linearizer = slLinearizer(manager.MODEL);
            addPoint(linearizer,[{'alt_cmd_ft'}; outputs]);
            for k = 1:numel(blocks)
                addPoint(linearizer,blocks{k},1);
            end
        end

        function siso = take_siso_model(manager,linearizer,name)
        % One SISO model of the plant that is in the analysis model.
            loop = strcmp(manager.BROKEN_LOOPS(:,1),name);
            if any(loop)
                point = [manager.MODEL '/' manager.BROKEN_LOOPS{loop,2}];
                siso  = getLoopTransfer(linearizer,point,-1);
                siso.InputName  = extractAfter(name,'BL_at_');
                siso.OutputName = siso.InputName;
            else
                output = extractAfter(name,'alt_cmd_to_');
                siso   = getIOTransfer(linearizer,'alt_cmd_ft',output);
            end
            siso.Name = name;
        end
    end
end

function close_model(model,was_open,variables,dirty,folders,temporary)
% Leave Simulink as it was before the SISO models were taken.
if was_open && bdIsLoaded(model)
    workspace = get_param(model,'ModelWorkspace');
    for k = 1:size(variables,2)
        assignin(workspace,variables{1,k},variables{2,k});
    end
    set_param(model,'Dirty',dirty);
elseif bdIsLoaded(model)
    bdclose(model);
end
if isempty(folders)
    Simulink.fileGenControl('reset');
else
    Simulink.fileGenControl('setConfig','config',folders);
end
[~] = rmdir(temporary,'s');
end
