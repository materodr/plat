function [trimcond,err,folder] = setup_gtm(target)
%SETUP_GTM Open the modified GTM, gtm_design_plat.slx, trimmed and ready.
% Use it in place of NASA's setup.m on a Mac with Apple silicon.
%
%   setup_gtm                                trims at 75 knots, level flight
%   setup_gtm(struct('alpha',3,'gamma',0))   trims at another condition
%   [trimcond,err,folder] = setup_gtm(...)   also returns the trim condition,
%                                            its error and the working folder
%
% Then, for example: [sys,londyn,latdyn] = linmodel();
%
% NASA's model is a link to its repository (a git submodule), fixed at one
% version. This function downloads that version when it is missing.
%
% It makes a temporary copy of NASA's folder, puts the modified model in it and
% adds it to the search path, so the files here and NASA's stay as they are and
% MATLAB stays in its current folder. To keep changes made to the model, save it
% elsewhere. The files that Simulink generates go to the temporary copy for the
% rest of the session.
%
% The model is open under the name gtm_design, which NASA's functions need.
%
% Changes from NASA's files:
%  1. gtm_design_plat.slx: gear_sfcn has no Apple silicon build, so the block
%     is replaced by zero force, moment and contact. Valid only in flight with
%     the gear up.
%  2. gtm_design_plat.slx: a third output has the positions of the 17 control
%     surfaces (deg) and of the 2 throttles (%).
%  3. linmodel.m: the corrected file of create_linear_models, with those outputs.

if nargin < 1, target = struct('eas',75,'gamma',0); end
model = 'gtm_design';
if bdIsLoaded(model)
    error('setup_gtm:modelOpen', ...
        'gtm_design is already open. Save what you need, close it and run setup_gtm again.');
end

here   = fileparts(mfilename('fullpath'));
folder = [tempname '_plat_gtm'];
fetch_nasa_model(here);
[copied,message] = copyfile( ...
    fullfile(here,'..','GTM_DesignSim','gtm_design'),folder);
assert(copied,'setup_gtm:copyFailed','NASA''s folder was not copied: %s',message);
copyfile(fullfile(here,'gtm_design_plat.slx'),fullfile(folder,'gtm_design.slx'),'f');
copyfile(fullfile(here,'create_linear_models','linmodel.m'),fullfile(folder,'mfiles','linmodel.m'),'f');
% Take the copy of an earlier run out of the search path
on_path = strsplit(path,pathsep);
earlier = on_path(contains(on_path,'_plat_gtm'));
if ~isempty(earlier), rmpath(earlier{:}); end
addpath(here,genpath(fullfile(folder,'config')),fullfile(folder,'mfiles'), ...
    fullfile(folder,'obj'),fullfile(folder,'libs'),folder);
Simulink.fileGenControl('set','CacheFolder',folder,'CodeGenFolder',folder);

try
    load_system(fullfile(folder,[model '.slx']));
    loadmws(init_design('GTM_T2'),model);
    [trimmed,~,trimcond,err] = trimgtm(target,'elev',1);
    loadmws(trimmed,model);
catch problem
    bdclose(model);
    rethrow(problem);
end
if usejava('desktop'), open_system(model); end
fprintf('gtm_design is ready in %s\n',folder);
end

function fetch_nasa_model(here)
% Download NASA's model at the version that plat uses, when the submodule is
% missing or at another version. Stops when that version can't be put in place.
nasa    = fullfile(here,'..','GTM_DesignSim');
present = @() isfile(fullfile(nasa,'gtm_design','setup.m'));
[failed,status] = system(sprintf('git -C "%s" submodule status -- "%s"',here,nasa));
if failed
    if present()
        warning('setup_gtm:versionNotChecked', ...
            'The version of NASA''s model was not checked, because git failed:\n%s',status);
    end
elseif ~startsWith(status,' ')   % a space means: at the version of plat
    disp('Getting NASA''s GTM from GitHub...');
    [failed,message] = system(sprintf( ...
        'git -C "%s" submodule update --init -- "%s"',here,nasa));
    if failed && present()
        error('setup_gtm:wrongVersion', ...
            'NASA''s model is not at the version that plat uses, and git could not change it:\n%s',message);
    end
    disp(message);
end
if ~present()
    error('setup_gtm:noModel',['NASA''s model is missing. In the plat folder, run:\n' ...
        '  git submodule update --init']);
end
end
