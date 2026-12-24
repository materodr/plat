function [sys_tot,sys_long,sys_lat,outputs] = linearize_gtm(model,scale)
%LINEARIZE_GTM Linear models of the GTM with disturbances to both sides.
%
%   [sys_tot,sys_long,sys_lat,outputs] = linearize_gtm(model)
%
% The model must be open, with the parameters of a trimmed condition in its
% workspace. Each state and each control x is disturbed by dx to both sides of
% the trim, on the whole nonlinear model, and each slope is the central
% difference
%
%   [f(x + dx) - f(x - dx)] / (2 dx)
%
% Where the slope is different on each side, such as that of the elevator at
% 0 deg with flaps, this gives the mean of the two sides.
%
% Inputs:
%   model - name of the open model
%   scale - optional, multiplies every disturbance (1 by default)
%
% Outputs:
%   sys_tot  - full model: 12 states, 9 inputs; its outputs are the states and
%              the positions of the surfaces and throttles
%   sys_long - longitudinal model: u, w, q, theta
%   sys_lat  - lateral-directional model: v, p, r, phi
%   outputs  - outputs of the nonlinear model at the trim
%
% The states, the inputs, their names and their units are those of NASA's
% linmodel.

if nargin < 2, scale = 1; end

state_names = {'u','v','w','p','q','r','Lat','Lon','Alt','phi','theta','psi'};
input_names = {'Elevator','Aileron','Rudder','L Spoiler','R Spoiler', ...
    'Flaps','Stabilizer','L Throttle','R Throttle'};
position_names = {'ElevLOB_pos','ElevLIB_pos','ElevROB_pos','ElevRIB_pos', ...
    'AileronL_pos','AileronR_pos','RudderUpper_pos','RudderLower_pos', ...
    'SpoilerLIB_pos','SpoilerLOB_pos','SpoilerRIB_pos','SpoilerROB_pos', ...
    'FlapsLIB_pos','FlapsLOB_pos','FlapsRIB_pos','FlapsROB_pos', ...
    'Stabilizer_pos','ThrottleL_pos','ThrottleR_pos'};

% Disturbances: ft/s, rad/s, rad, ft and rad for the states; deg and % for the
% controls. The slopes are the same from 0.1 to 10 times these sizes; larger
% ones reach the next points of the aerodynamic tables.
state_steps = scale*[0.1 0.1 0.1  1e-3 1e-3 1e-3  1e-6 1e-6 1  1e-3 1e-3 1e-3];
input_steps = scale*[0.05 0.05 0.05 0.05 0.05 0.05 0.05 0.1 0.1];

% Each column has the surfaces that one input moves, of the 19 of the model
groups = blkdiag(ones(4,1),ones(2,1),ones(2,1),ones(2,1),ones(2,1),ones(4,1),1,1,1);

% Compile the model in linearize mode, to call it directly
set_param(model,'InlineParams','off');
appendmws(struct('LinearizeModeOn',1),model);
restore = onCleanup(@() appendmws(struct('LinearizeModeOn',0),model));
[~,states,names] = feval(model,[],[],[],'compile');
terminate = onCleanup(@() feval(model,[],[],[],'term'));
eom = find(strcmp(names,[model '/GTM_T2/EOM/Integrator']));

[~,outputs] = evaluate(model,states,eom,zeros(12,1),zeros(19,1));

A = zeros(12); C = zeros(31,12);
for k = 1:12
    change = zeros(12,1);
    change(k) = state_steps(k);
    [rates_up,outputs_up]     = evaluate(model,states,eom, change,zeros(19,1));
    [rates_down,outputs_down] = evaluate(model,states,eom,-change,zeros(19,1));
    A(:,k) = (rates_up - rates_down)/(2*state_steps(k));
    C(:,k) = (outputs_up(7:37) - outputs_down(7:37))/(2*state_steps(k));
end
B = zeros(12,9); D = zeros(31,9);
for k = 1:9
    change = groups(:,k)*input_steps(k);
    [rates_up,outputs_up]     = evaluate(model,states,eom,zeros(12,1), change);
    [rates_down,outputs_down] = evaluate(model,states,eom,zeros(12,1),-change);
    B(:,k) = (rates_up - rates_down)/(2*input_steps(k));
    D(:,k) = (outputs_up(7:37) - outputs_down(7:37))/(2*input_steps(k));
end
% C and D hold only 0, 1 and -1: remove the rounding of the differences
C = round(C,4);
D = round(D,4);

sys_tot = ss(A,B,C,D,'StateName',state_names,'InputName',input_names, ...
    'OutputName',[state_names position_names]);
sys_long = reduced_model(sys_tot,[1 3 5 11],[1 4 5 8 9]);
sys_lat  = reduced_model(sys_tot,[2 4 6 10],[2 3 4 5]);
end

function [rates,outputs] = evaluate(model,states,eom,state_change,surface_change)
% Rates of the 12 states and outputs of the nonlinear model near the trim.
states(eom) = states(eom) + state_change;
inputs  = [zeros(4,1); surface_change];   % the first 4 are for the trim mode
time    = 1e-3;                           % s, not zero, as in trimgtm
outputs = feval(model,time,states,inputs,'outputs');
rates   = feval(model,time,states,inputs,'derivs');
rates   = rates(eom);
end

function reduced = reduced_model(full,states,inputs)
% Keep some states and inputs, and the positions that these inputs move.
moved   = 12 + find(any(full.D(13:31,inputs),2)).';
reduced = ss(full.A(states,states),full.B(states,inputs), ...
    full.C([states moved],states),full.D([states moved],inputs), ...
    'StateName',full.StateName(states),'InputName',full.InputName(inputs), ...
    'OutputName',full.OutputName([states moved]));
end
