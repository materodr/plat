%PLOT_ENVELOPES Plot the weight-CG and the altitude-speed envelopes of the GTM.
%
% Runs no simulation: all the data is saved below. It was computed on
% 2026-12-24 with NASA's gtm_design, with the landing gear block replaced by
% zeros (gear up), in MATLAB R2026b.

%% Weight-CG data
% What the two fuel tanks (5.74 lb each) can give, from AC_baseparams_T2.m.
% NASA's files give no forward or aft CG limit, so this is the range of
% possible loadings, not a certified envelope. Each corner is a load case,
% with the number that linearization_batch uses:
%   1 full fuel, 2 aft tank empty, 3 no fuel, 4 forward tank empty
% Columns: CG (% MAC), weight (lb)
fuel_envelope = [ ...
    21.990  57.75     % load case 1: both tanks full, the default loading
    19.452  54.88
    16.634  52.01     % load case 2: aft tank empty, forward tank full
    18.203  49.14
    19.968  46.27     % load case 3: both tanks empty
    22.920  49.14
    25.547  52.01     % load case 4: forward tank empty, aft tank full
    23.675  54.88
    21.990  57.75];
load_cases   = fuel_envelope([1 3 5 7],:);   % the corners, in number order
fuel_burn    = fuel_envelope(1:5,:);   % the model empties the aft tank first
reference_cg = 25;                     % % MAC, reference CG of the model

%% Altitude-speed data
% Trimmed level flight at load case 1 (57.75 lb, CG at 21.99% MAC),
% flaps and gear up. Each speed is where the throttle reaches 100%.
% Columns: altitude (ft), lowest and highest equivalent airspeed (knots)
power_limits = [ ...
        0   43.7  176.6
     2500   45.7  168.8
     5000   47.6  161.2
     7500   49.8  153.8
    10000   51.7  146.5
    12500   52.7  139.2
    15000   53.3  132.1
    17500   53.4  124.9
    20000   53.8  117.6
    22500   54.3  110.3
    25000   54.8  104.5
    27500   55.4   98.4
    30000   56.0   91.8
    31000   56.2   88.8
    32000   56.4   85.1
    32500   56.6   79.3
    33000   56.9   70.8
    34000   57.5   68.0
    34500   57.8   66.1
    35000   58.0   59.5
    35530   58.5   58.5];     % ceiling

% NASA's stall speed with no flaps, 51.6 knots at 49.6 lb (AC_calcparams_T2.m),
% scaled to the default weight
stall_speed = 51.6*sqrt(57.75/49.6);   % knots

%% Plot the weight-CG envelope
figure('Name','GTM weight-CG envelope','Color','w');
hold on; grid on; box on;
fill(fuel_envelope(:,1),fuel_envelope(:,2),[0.80 0.88 0.97], ...
    'EdgeColor',[0 0.32 0.65],'LineWidth',1.5,'DisplayName','Possible fuel loadings');
plot(fuel_burn(:,1),fuel_burn(:,2),'--','Color',[0.80 0.33 0], ...
    'LineWidth',2,'DisplayName','Fuel burn in the model');
plot(load_cases(:,1),load_cases(:,2),'o','MarkerSize',18,'LineWidth',1.5, ...
    'MarkerFaceColor','w','MarkerEdgeColor','k','DisplayName','Load cases');
for number = 1:4
    text(load_cases(number,1),load_cases(number,2),sprintf('%d',number), ...
        'FontWeight','bold','HorizontalAlignment','center');
end
xline(reference_cg,':k','LineWidth',1.2,'DisplayName','Reference CG');
text(21.99,58.4,'Full fuel','HorizontalAlignment','center','VerticalAlignment','bottom');
text(16.1,52.01,'Aft tank empty','HorizontalAlignment','right');
text(26.1,52.01,'Forward tank empty');
text(19.968,45.6,'No fuel','HorizontalAlignment','center','VerticalAlignment','top');
xlim([12 30]); ylim([44 60]); xticks(12:2:30);
xlabel('CG position (% MAC)'); ylabel('Weight (lb)');
title('GTM weight-CG envelope');
legend('Location','southeast');

%% Plot the altitude-speed envelope
altitude  = power_limits(:,1);
min_speed = max(power_limits(:,2),stall_speed);
max_speed = power_limits(:,3);

figure('Name','GTM altitude-speed envelope','Color','w');
hold on; grid on; box on;
fill([min_speed; flipud(max_speed)],[altitude; flipud(altitude)],[0.80 0.88 0.97], ...
    'EdgeColor','none','DisplayName','Level flight possible');
plot(max_speed,altitude,'Color',[0 0.32 0.65],'LineWidth',2, ...
    'DisplayName','Highest speed (100% throttle)');
plot(power_limits(:,2),altitude,'--','Color',[0 0.32 0.65],'LineWidth',1.2, ...
    'DisplayName','Lowest speed (100% throttle)');
plot(stall_speed*[1 1],[0 altitude(end)],'Color',[0.75 0.10 0.10],'LineWidth',2, ...
    'DisplayName',sprintf('Stall speed (%.1f knots)',stall_speed));
plot(max_speed(end),altitude(end),'ko','MarkerFaceColor','k', ...
    'DisplayName',sprintf('Ceiling (%.0f ft)',altitude(end)));
xlim([30 190]); ylim([0 40000]);
ax = gca; ax.YAxis.Exponent = 0; ytickformat('%,.0f');
xlabel('Equivalent airspeed (knots)'); ylabel('Altitude (ft)');
title({'GTM altitude-speed envelope','Load case 1: 57.75 lb, CG at 21.99% MAC, flaps and gear up'});
legend('Location','northeast');
