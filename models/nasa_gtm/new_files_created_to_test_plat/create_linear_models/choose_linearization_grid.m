function grid = choose_linearization_grid(load_cases,flaps,speeds,altitudes)
%CHOOSE_LINEARIZATION_GRID All the combinations of load case, flaps, speed and altitude.
%
%   grid = choose_linearization_grid(load_cases,flaps,speeds,altitudes)
%
% Inputs:
%   load_cases - vector of load case numbers
%   flaps      - vector of flap positions (deg), from 0 to 30
%   speeds     - vector of equivalent airspeeds (knots)
%   altitudes  - vector of altitudes (ft)
%
% Output:
%   grid       - matrix with one row for each combination: column 1 is the
%                load case, column 2 the flaps, column 3 the speed and column 4
%                the altitude. The speed changes first, then the altitude, then
%                the flaps, then the load case.
%
% Example: choose_linearization_grid(1,[0 15],[75 85],800) gives
%   1    0   75   800
%   1    0   85   800
%   1   15   75   800
%   1   15   85   800

validateattributes(load_cases,{'numeric'},{'vector','integer','positive'});
validateattributes(flaps,{'numeric'},{'vector','real','>=',0,'<=',30});
validateattributes(speeds,{'numeric'},{'vector','real','finite','positive'});
validateattributes(altitudes,{'numeric'},{'vector','real','finite'});

[speed_grid,altitude_grid,flap_grid,load_case_grid] = ...
    ndgrid(speeds,altitudes,flaps,load_cases);
grid = [load_case_grid(:) flap_grid(:) speed_grid(:) altitude_grid(:)];
end
