function rows = version_information(kind,file)
%VERSION_INFORMATION Name and version of a file, for the results of plat.
%
%   rows = version_information(kind,file)
%
% Inputs:
%   kind - what the file is, such as 'analysis model manager'
%   file - its full path
%
% Output:
%   rows - cell matrix with a name in column 1 and a text in column 2: the name
%          of the file, its version control (Git, SVN or none), the link of the
%          repository and the revision of the last change of the file. The
%          revision says when the file has changes that aren't committed.
[folder,name,extension] = fileparts(file);
file_name = [name extension];
git = 'git --no-pager --no-optional-locks ';
control  = 'none';
link     = '';
revision = '';
if ~isempty(ask(folder,[git 'ls-files --'],file_name))
    control  = 'Git';
    link     = ask(folder,[git 'remote get-url origin']);
    revision = ask(folder,[git 'log -1 --format=%H --'],file_name);
    changes  = ask(folder,[git 'status --porcelain --'],file_name);
elseif ~isempty(ask(folder,'svn info --show-item url',file_name))
    control  = 'SVN';
    link     = ask(folder,'svn info --show-item url',file_name);
    revision = ask(folder,'svn info --show-item last-changed-revision',file_name);
    changes  = ask(folder,'svn status -q',file_name);
end
if ~strcmp(control,'none') && ~isempty(changes)
    revision = strtrim([revision ' (modified)']);
end
% A link may hold a user name and a password, which don't go to the results
link = regexprep(link,'^(\w+://)[^/@]*@','$1');
rows = {kind                        file_name
        [kind ' version control']   control
        [kind ' link']              link
        [kind ' revision']          revision};
end

function answer = ask(folder,command,file_name)
% Run a command of Git or SVN in a folder. The answer is '' when it fails.
% Without a pager and an input, no command waits for a key.
if nargin > 2
    command = [command ' "' file_name '"'];
end
back = cd(folder);
restore = onCleanup(@() cd(back));
if ispc
    silent = ' <nul 2>nul';
else
    silent = ' </dev/null 2>/dev/null';
end
[status,answer] = system([command silent]);
answer = strtrim(answer);
if status ~= 0
    answer = '';
end
end
