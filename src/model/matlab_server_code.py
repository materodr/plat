"""The MATLAB code that runs in the MATLAB that the app starts.

It is a text of Python so that the standalone executable holds it
without a file of its own. It waits for the requests of
model.matlab_link in a folder and writes an answer to each one.
"""

SERVER_NAME_STR = "plat_server"
READY_FILE_STR = "ready"
ALIVE_FILE_STR = "alive"
REQUEST_FILE_STR = "request.json"
ANSWER_FILE_STR = "answer.json"
MATRIX_FILE_STR = "matrix.mat"
# HLFR-00213: the cell matrix that plat adds to the SISO matrix file.
SUBINDEX_FILE_STR = "subindex.mat"
# MATLAB ends by itself when the app stops showing that it is alive, for
# example after a crash (LLFR-00200).
ALIVE_LIMIT_S = 120.0

SERVER_CODE_STR = r"""function plat_server(folder)
% Answer the requests of plat until it closes or removes the folder.
    fclose(fopen(fullfile(folder,'ready'),'w'));
    request_file = fullfile(folder,'request.json');
    checked = tic;
    old_count = 0;
    while true
        if isfile(request_file)
            request = jsondecode(fileread(request_file,'Encoding','UTF-8'));
            delete(request_file);
            answer_request(folder,request);
        elseif toc(checked) > 5
            checked = tic;
            alive = dir(fullfile(folder,'alive'));
            if isempty(alive)
                return
            end
            % After the computer sleeps, the file is old until plat renews
            % it, so only a file that stays old ends MATLAB.
            if (now-alive.datenum)*86400 > ALIVE_LIMIT %#ok<TNOW1>
                old_count = old_count+1;
            else
                old_count = 0;
            end
            if old_count > 3
                return
            end
        end
        pause(0.1);
    end
end

function answer_request(folder,request)
% Write the answer, or the reason why the manager can't be used.
    answer = struct('id',request.id,'problem','','names',{{}},'types',{{}}, ...
        'values',{{}});
    try
        if isfield(request,'models')
            create_siso_matrix(folder,request);
        elseif isfield(request,'reads_information')
            [answer.names,answer.values] = read_versions(request.manager);
        else
            [answer.names,answer.types] = read_siso_models(request.manager);
        end
    catch problem
        answer.problem = problem.message;
        if isempty(answer.problem)
            answer.problem = problem.identifier;
        end
    end
    file = fopen(fullfile(folder,'answer.part'),'w','n','UTF-8');
    fwrite(file,jsonencode(answer),'char');
    fclose(file);
    movefile(fullfile(folder,'answer.part'),fullfile(folder,'answer.json'));
end

function create_siso_matrix(folder,request)
% Save the SISO matrix of a manager with the information of the case.
    back = pwd;
    restore = onCleanup(@() cd(back));
    [manager,returns_information] = create_manager(request.manager);
    models = cellstr(request.models);
    siso_names = cellstr(request.siso_names);
    [~,name,extension] = fileparts(request.manager);
    manager_information = {'analysis model manager',[name extension]};
    try
        if returns_information
            [siso_matrix,manager_information] = ...
                manager.get_siso_models(models(:)',siso_names(:)');
        else
            siso_matrix = manager.get_siso_models(models(:)',siso_names(:)');
        end
    catch problem
        error('plat:manager','Its method get_siso_models failed: %s', ...
            problem.message);
    end
    expected = [numel(models) numel(siso_names)]+1;
    if ~iscell(siso_matrix) || ~isequal(size(siso_matrix),expected)
        error('plat:manager',['Its method get_siso_models doesn''t ' ...
            'return a cell matrix with one row for each linear model and ' ...
            'one column for each SISO system, besides their names.']);
    end
    check_names(siso_matrix,models,siso_names);
    manager_information = read_information(manager_information, ...
        'The second output of its method get_siso_models');
    information = reshape(cellstr(request.information),2,[])';
    a_b_c_d_matrix = read_numbers(siso_matrix,models,siso_names);
    [names,types] = read_siso_models(request.manager);
    [is_known,places] = ismember(siso_names(:),names(:));
    if ~all(is_known)
        error('plat:manager','It has no SISO system %s.', ...
            strjoin(siso_names(~is_known),', '));
    end
    types = types(:);
    siso_types = [siso_names(:) types(places)];
    copied = load(fullfile(folder,'subindex.mat'),'subindex');
    subindex = copied.subindex;
    save(fullfile(folder,'matrix.mat'), ...
        'information','manager_information','siso_matrix', ...
        'a_b_c_d_matrix','siso_types','subindex','-mat','-v7');
end

function [names,values] = read_versions(manager_file)
% Read the current versions of a manager, or nothing without the method.
    back = pwd;
    restore = onCleanup(@() cd(back));
    names = {};
    values = {};
    manager = create_manager(manager_file);
    if ~ismethod(manager,'get_information')
        return
    end
    try
        rows = manager.get_information();
    catch problem
        error('plat:manager','Its method get_information failed: %s', ...
            problem.message);
    end
    rows = read_information(rows,'The output of its method get_information');
    names = rows(:,1);
    values = rows(:,2);
end

function rows = read_information(rows,origin)
% Check the information about the manager, and write its texts as char.
    is_text = @(value) (ischar(value) && (isrow(value) || ...
        isempty(value))) || (isstring(value) && isscalar(value) && ...
        ~ismissing(value));
    is_value = @(value) is_text(value) || ...
        (isnumeric(value) && isscalar(value) && isreal(value));
    if ~iscell(rows) || ~ismatrix(rows) || size(rows,2) ~= 2 || ...
            isempty(rows) || ~all(cellfun(is_text,rows(:,1))) || ...
            any(strlength(string(rows(:,1))) == 0) || ...
            ~all(cellfun(is_value,rows(:,2)))
        error('plat:manager',['%s isn''t a cell matrix with a name and ' ...
            'a text or number in each row.'],origin);
    end
    for place = 1:numel(rows)
        if isnumeric(rows{place})
            rows{place} = double(rows{place});
        else
            rows{place} = char(rows{place});
        end
    end
end

function check_names(siso_matrix,models,siso_names)
% Another order would give the results to the wrong model or system.
    [~,names,extensions] = cellfun(@fileparts,models(:), ...
        'UniformOutput',false);
    try
        is_right = isequal(cellstr(string(siso_matrix(2:end,1))), ...
            strcat(names,extensions)) && isequal( ...
            cellstr(string(siso_matrix(1,2:end)))',siso_names(:));
    catch
        is_right = false;
    end
    if ~is_right
        error('plat:manager',['Its method get_siso_models doesn''t ' ...
            'return the file names of the linear models in the first ' ...
            'column and the names of the SISO systems in the first row, ' ...
            'in the order in which plat asked for them.']);
    end
end

function a_b_c_d_matrix = read_numbers(siso_matrix,models,siso_names)
% Write each SISO system as {A,B,C,D}, which plat can read.
    a_b_c_d_matrix = cell(size(siso_matrix));
    a_b_c_d_matrix{1,1} = 'model';
    for row = 1:numel(models)
        [~,name,extension] = fileparts(models{row});
        a_b_c_d_matrix{row+1,1} = [name extension];
        for column = 1:numel(siso_names)
            a_b_c_d_matrix{1,column+1} = siso_names{column};
            where = sprintf('%s of %s',siso_names{column},[name extension]);
            try
                system = ss(siso_matrix{row+1,column+1});
            catch problem
                error('plat:system','%s isn''t a linear system: %s', ...
                    where,problem.message);
            end
            if ~isequal(size(system),[1 1])
                error('plat:system', ...
                    '%s doesn''t have one input and one output.',where);
            elseif system.Ts ~= 0
                error('plat:system',['%s is discrete. plat only ' ...
                    'analyses continuous systems.'],where);
            elseif hasdelay(system)
                error('plat:system',['%s has a delay. Replace it in the ' ...
                    'manager, for example with pade.'],where);
            end
            try
                [a,b,c,d] = ssdata(system);
            catch problem
                error('plat:system', ...
                    '%s has no matrices A, B, C and D: %s', ...
                    where,problem.message);
            end
            a_b_c_d_matrix{row+1,column+1} = ...
                {full(a),full(b),full(c),full(d)};
        end
    end
end

function [manager,returns_information] = create_manager(manager_file)
% Create the object of a manager, in whose folder MATLAB then is. The second
% output tells whether get_siso_models has a second output.
    [manager_folder,name] = fileparts(manager_file);
    cd(manager_folder);
    clear(name);
    rehash;
    class = meta.class.fromName(name);
    if isempty(class)
        error('plat:manager','It isn''t a MATLAB class.');
    end
    missing = setdiff({'get_siso_model_names','get_siso_models'}, ...
        {class.MethodList.Name});
    if ~isempty(missing)
        error('plat:manager','It has no method %s.', ...
            strjoin(missing,' and no method '));
    end
    manager = feval(name);
    methods = class.MethodList(strcmp({class.MethodList.Name}, ...
        'get_siso_models'));
    returns_information = numel(methods(1).OutputNames) > 1;
end

function [names,types] = read_siso_models(manager_file)
% Read the names and types of the SISO systems of a manager.
    back = pwd;
    restore = onCleanup(@() cd(back));
    manager = create_manager(manager_file);
    try
        table = manager.get_siso_model_names();
    catch problem
        error('plat:manager','Its method get_siso_model_names failed: %s', ...
            problem.message);
    end
    is_text = @(value) (ischar(value) && isrow(value)) || ...
        (isstring(value) && isscalar(value) && ~ismissing(value));
    if ~iscell(table) || ~ismatrix(table) || size(table,2) ~= 2 || ...
            isempty(table) || ~all(cellfun(is_text,table),'all')
        error('plat:manager',['Its method get_siso_model_names doesn''t ' ...
            'return a cell matrix with the name and the type of a SISO ' ...
            'model in each row.']);
    end
    names = cellstr(string(table(:,1)));
    types = cellstr(string(table(:,2)));
end
""".replace("ALIVE_LIMIT", str(ALIVE_LIMIT_S))
