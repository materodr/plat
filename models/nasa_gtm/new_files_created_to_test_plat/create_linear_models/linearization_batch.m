%LINEARIZATION_BATCH Linear models of the GTM over load cases, flaps, speeds and altitudes.
%
% For each row of the matrix of choose_linearization_grid, trims the model in
% level flight, linearizes it and writes one .mat file in the folder
% linear_models, next to this script. Each file holds:
%   sys_tot  - state-space object of the full model, 12 states
%   sys_long - state-space object of the longitudinal model: Vtot, alpha,
%              q, theta
%   sys_lat  - state-space object of the lateral-directional model: v, p, r, phi
%   y_trim   - cell: column 1 has the names of the outputs of the nonlinear
%              model, column 2 their values at the point where it was linearized;
%              the last ones are nz, the load factor along the body z axis, and
%              load_case, weight and cg, the loading of the aircraft
%
% The names of the files start with plm, for plant linear model. Then they have
% the load case, the flaps (deg), the true airspeed (knots), the altitude (ft),
% alpha, gamma and the stabilizer (deg), for example
%   plm_gtm_lc1_flap15_tas82p42kt_alt2000ft_alpha2p72_gamma0p00_stab0p00.mat
% The decimal point is written p in a positive value and n in a negative one:
% 3.25 is 3p25 and -2.75 is 2n75.
%
% The nonlinear model is gtm_design_plat.slx, opened by setup_gtm. The outputs
% that end with _pos are the positions of the surfaces and throttles. sys_long
% and sys_lat have those that their inputs move.
%
% Units of y_trim: eas and tas in knots; alpha, beta, gamma and gndtrack
% in deg; u, v, w in ft/s; p, q, r in rad/s; Lat, Lon, phi, theta, psi in rad;
% Alt in ft; the surfaces in deg, the throttles in % and nz in g; load_case is
% the number of the load case, weight is in lb and cg in % MAC. The linear
% models use the same units, but alpha is in rad in sys_long. Vtot, the total
% speed, is in ft/s.
%
% A point where the aircraft can't hold level flight, for example because it
% needs more than full throttle, is skipped, with a warning.
%
% The trim is solved here, and not with NASA's trimgtm, which fails at many
% points that the aircraft can fly.
%
% The linear models come from linearize_gtm, which disturbs the nonlinear model to
% both sides of the trim, and not from NASA's linmodel.

%% Choose the grid here
load_cases = [1 2 3 4];         % numbers of the points of plot_envelopes:
                                %   1 full fuel        57.75 lb, CG 21.99% MAC
                                %   2 aft tank empty   52.01 lb, CG 16.63% MAC
                                %   3 no fuel          46.27 lb, CG 19.97% MAC
                                %   4 fwd tank empty   52.01 lb, CG 25.55% MAC
flaps      = [0 15 30];        % flap position, deg, from 0 (up) to 30 (down)
speeds     = [70 80 90 100];    % equivalent airspeed, knots
altitudes  = [800 2000 5000];   % ft

%% Choose the surface that trims the pitch here
pitch_surface = 'stab';   % 'stab': the stabilizer trims, with the elevators at 0
                          % 'elev': the elevators trim, with the stabilizer at 0

%% Settings
model          = 'gtm_design';
batch_folder   = fileparts(mfilename('fullpath'));
output_folder  = fullfile(batch_folder,'linear_models');

addpath(batch_folder,fileparts(batch_folder));
if ~isfolder(output_folder), mkdir(output_folder); end

%% Trim and linearize each point
grid = choose_linearization_grid(load_cases,flaps,speeds,altitudes);
setup_gtm(struct('eas',75,'gamma',0));   % opens a temporary copy of the model
start   = grabmws(model);
skipped = 0;
try
    trims = repmat(struct('parameters',[],'problem',''),size(grid,1),1);
    for setting = unique(grid(:,1:2),'rows').'   % load case and flaps
        rows = grid(:,1) == setting(1) & grid(:,2) == setting(2);
        trims(rows) = trim_points(model,start,setting(1),setting(2),grid(rows,3:4), ...
            pitch_surface);
    end
    for row = 1:size(grid,1)
        load_case = grid(row,1);
        flap      = grid(row,2);
        speed     = grid(row,3);
        altitude  = grid(row,4);
        if ~isempty(trims(row).problem)
            warning('linearization_batch:noTrim',...
                'Load case %d, flaps %g deg, %g knots and %g ft skipped: %s.', ...
                load_case,flap,speed,altitude,trims(row).problem);
            skipped = skipped + 1;
            continue
        end
        loadmws(trims(row).parameters,model);

        [sys_tot,sys_long,sys_lat,outputs] = linearize_gtm(model);
        output_names = [{'eas';'tas';'alpha';'beta';'gamma';'gndtrack'}; ...
                        sys_tot.OutputName];
        parameters = trims(row).parameters;
        cg = 100*(-parameters.cg_pos0(1)-parameters.le_mac)/parameters.Cbar;   % % MAC
        y_trim = [output_names num2cell(outputs)
                  {'load_case' load_case; 'weight' parameters.w0; 'cg' cg}];

        file_name = plm_file_name(load_case,flap,altitude,y_trim);
        save(fullfile(output_folder,[file_name '.mat']),'sys_tot', ...
            'sys_long','sys_lat','y_trim');
        fprintf('%d of %d: %s.mat\n',row,size(grid,1),file_name);
    end
catch problem
    bdclose(model);
    rethrow(problem);
end
bdclose(model);
fprintf('%d of %d linear models saved in %s\n', ...
    size(grid,1)-skipped,size(grid,1),output_folder);

%% Functions
function name = plm_file_name(load_case,flap,altitude,y_trim)
% Name of the .mat file of a linear model, without .mat. y_trim has the values
% of the true airspeed, alpha, gamma and the stabilizer.
value = @(output) y_trim{strcmp(y_trim(:,1),output),2};
name = sprintf('plm_gtm_lc%d_flap%s_tas%skt_alt%sft_alpha%s_gamma%s_stab%s', ...
    load_case,number_text(flap,'%g'),number_text(value('tas'),'%.2f'), ...
    number_text(altitude,'%g'),number_text(value('alpha'),'%.2f'), ...
    number_text(value('gamma'),'%.2f'),number_text(value('Stabilizer_pos'),'%.2f'));
end

function text = number_text(number,format)
% Text of a number for a file name: p for the decimal point of a positive
% number, n for that of a negative one. A negative whole number gets n0.
number = round(number,2);
text = sprintf(format,abs(number));
if number >= 0
    text = strrep(text,'.','p');
elseif contains(text,'.')
    text = strrep(text,'.','n');
else
    text = [text 'n0'];
end
end

function parameters = set_load_case(parameters,load_case)
% Set the weight, the CG and the inertia of a load case, with the equations
% that the model uses for the fuel burned.
%
% They are set directly, and not with FuelUsed_Init, because linmodel ignores
% the fuel used: it would linearize every load case with full fuel.
switch load_case
    case 1, aft_used = 0;                  fwd_used = 0;
    case 2, aft_used = parameters.aftfuel; fwd_used = 0;
    case 3, aft_used = parameters.aftfuel; fwd_used = parameters.fwdfuel;
    case 4, aft_used = 0;                  fwd_used = parameters.fwdfuel;
    otherwise
        error('linearization_batch:loadCase','There is no load case %d.',load_case);
end
used   = aft_used + fwd_used;
weight = parameters.w0 - used;
parameters.cg_pos0 = (parameters.w0*parameters.cg_pos0 ...
    - aft_used*parameters.aftfuel_pos - fwd_used*parameters.fwdfuel_pos)/weight;
parameters.w0 = weight;
change = @(p) polyval(p,used) - polyval(p,0);
parameters.Inertia0(1:3) = parameters.Inertia0(1:3) + ...
    [change(parameters.Ixx_model) change(parameters.Iyy_model) change(parameters.Izz_model)];
end

function trims = trim_points(model,start,load_case,flap,points,pitch_surface)
% Trim the model in level flight, with a load case and flaps, at each row of points:
% speed (knots, equivalent airspeed) and altitude (ft). start has the
% parameters of the model trimmed at 75 knots with full fuel and flaps up.
% Returns, for each row, the parameters of the trimmed model, or the problem.
pitch_surface = validatestring(pitch_surface,{'stab','elev'});
use_stab = strcmp(pitch_surface,'stab');
if use_stab
    pitch_limits = [-12 4];    % deg, the limits of NASA's trimgtm
else
    pitch_limits = [-30 20];   % deg, the limits of the elevator servos
end
trims = repmat(struct('parameters',[],'problem',''),size(points,1),1);
start.bias.flaps = flap;
% The surface that doesn't trim stays at 0, also while the trim is solved
pitch_start = start.bias.elevator + start.bias.stabilizer;
start.bias.elevator   = 0;
start.bias.stabilizer = 0;
loadmws(set_load_case(start,load_case),model);

% Compile the model in trim mode, to call it directly
set_param(model,'InlineParams','off');
appendmws(struct('TrimModeOn',1,'TrimWithStab',double(use_stab)),model);
[~,states,state_names] = feval(model,[],[],[],'compile');
terminate = onCleanup(@() feval(model,[],[],[],'term'));
eom = find(strcmp(state_names,[model '/GTM_T2/EOM/Integrator']));

residual = @(unknowns,point) trim_residual(model,states,eom,unknowns,point);

% Unknowns: u, v, w, phi, theta, stabilizer or elevator, aileron, rudder, throttle
known_unknowns = [start.StatesInp([1 2 3 10 11]); pitch_start; ...
    start.bias.aileron; start.bias.rudder; start.bias.throttle];
known_points   = [75 start.StatesInp(9)];
[known_unknowns,solved] = solve_trim(residual,known_unknowns,known_points);
assert(solved,'linearization_batch:start', ...
    'Load case %d with flaps %g was not trimmed at 75 knots.',load_case,flap);

for row = 1:size(points,1)
    % Start from the nearest point already solved
    [~,nearest] = min(vecnorm((known_points-points(row,:))./step_size,Inf,2));
    [unknowns,solved] = follow_trim(residual,known_unknowns(:,nearest), ...
        known_points(nearest,:),points(row,:));
    if solved
        known_unknowns(:,end+1) = unknowns; %#ok<AGROW>
        known_points(end+1,:)   = points(row,:); %#ok<AGROW>
    end
    if ~solved
        trims(row).problem = 'the trim was not solved';
    elseif unknowns(9) > 100
        trims(row).problem = sprintf('it needs %.0f%% throttle',unknowns(9));
    elseif unknowns(6) < pitch_limits(1) || unknowns(6) > pitch_limits(2)
        trims(row).problem = sprintf('it needs %.1f deg of %s, and the limits are %g and %g', ...
            unknowns(6),pitch_surface,pitch_limits);
    elseif unknowns(9) < 0 || abs(unknowns(7)) > 20 || abs(unknowns(8)) > 30
        trims(row).problem = 'it needs a control beyond its limit';
    else
        parameters = set_load_case(init_design('GTM_T2'),load_case);
        parameters.StatesInp([1 2 3 10 11]) = unknowns(1:5);
        parameters.StatesInp(4:6)  = 0;
        parameters.StatesInp(9)    = points(row,2);
        parameters.bias.flaps      = flap;
        parameters.bias.elevator   = 0;
        parameters.bias.stabilizer = 0;
        if use_stab
            parameters.bias.stabilizer = unknowns(6);
        else
            parameters.bias.elevator = unknowns(6);
        end
        parameters.bias.aileron    = unknowns(7);
        parameters.bias.rudder     = unknowns(8);
        parameters.bias.throttle   = unknowns(9);
        trims(row).parameters = parameters;
    end
end
end

function [unknowns,solved] = follow_trim(residual,unknowns,from,to)
% Go from a trimmed point to another in small steps, each one solved from the
% solution of the one before. A step that fails is halved.
done = 0;
step = 1/max(1,ceil(max(abs(to-from)./step_size)));
while done < 1
    next = min(1,done+step);
    [trial,solved] = solve_trim(residual,unknowns,from+next*(to-from));
    if solved
        unknowns = trial;
        done = next;
    else
        step = step/2;
        if step < 1e-4, return, end
    end
end
[unknowns,solved] = solve_trim(residual,unknowns,to);
end

function [unknowns,solved] = solve_trim(residual,unknowns,point)
% Newton's method with numerical derivatives and a line search.
solved = false;
delta  = 1e-4*[1 1 1 0.01 0.01 1 1 1 1];
for iteration = 1:40
    error_now = residual(unknowns,point);
    if max(abs(error_now)) < 1e-8, solved = true; return, end
    jacobian = zeros(9);
    for k = 1:9
        change = zeros(9,1);
        change(k) = delta(k);
        jacobian(:,k) = (residual(unknowns+change,point) ...
                       - residual(unknowns-change,point))/(2*delta(k));
    end
    if any(~isfinite(jacobian(:))) || rcond(jacobian) < 1e-16, return, end
    direction = -jacobian\error_now;
    fraction = 1;
    while ~(norm(residual(unknowns+fraction*direction,point)) < norm(error_now))
        fraction = fraction/2;
        if fraction < 1e-3, return, end
    end
    unknowns = unknowns + fraction*direction;
end
end

function errors = trim_residual(model,states,eom,unknowns,point)
% Zero in trim: the six accelerations and the errors of the equivalent
% airspeed, the flight path angle and the sideslip.
states(eom(1:3))   = unknowns(1:3);
states(eom(4:6))   = 0;
states(eom(9))     = point(2);
states(eom(10:11)) = unknowns(4:5);
inputs = zeros(23,1);
inputs(1:4) = unknowns(6:9);
time = 1e-3;   % s, not zero, as in trimgtm
outputs     = feval(model,time,states,inputs,'outputs');
derivatives = feval(model,time,states,inputs,'derivs');
errors = [derivatives(eom(1:6)); outputs(1)-point(1); outputs(5); outputs(4)];
end

function step = step_size()
% Largest step between two trims: knots and ft.
step = [5 5000];
end
