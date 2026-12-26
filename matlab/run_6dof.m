% Compares fly6.m (6-DOF, in progress) with fly.m (planar 3-DOF) and writes ../results/compare_3dof_6dof.csv. Takes about 2 minutes.
% The 3-DOF columns are NaN where that model cannot run the case (body lift in the flight, fin cant).
cd(fileparts(mfilename('fullpath'))); d = jsondecode(fileread('../design.json')); mt = masses(d); mo = motor_read("H100W");
%    wind  body lift  cant of fins 1, 2, 3 (deg)
C = [0 0 0 0 0; 2 0 0 0 0; 4 0 0 0 0; 6 0 0 0 0; 8 0 0 0 0; 10 0 0 0 0
     4 1 0 0 0; 0 0 .5 .5 .5; 4 1 .5 .5 .5; 4 1 .5 0 0];
T = table();
for i = 1:size(C,1)
    c = C(i,:); s = fly6(d,mt,mo,c(1),struct('body_lift',c(2)==1,'cant_deg',c(3:5))); r3 = nan(1,4);
    if ~any(c(2:5)), p = fly(d,mt,mo,c(1)); r3 = [p.apogee p.Vmax p.vrail p.drift_apo]; end
    k = s.t > s.trail & s.V >= s.vrail;                               % the fast part of the flight, after the rail
    T = [T; table(c(1),c(2),c(3),c(4),c(5),r3(1),s.apogee,r3(2),s.Vmax,r3(3),s.vrail,r3(4),s.xy_apo(1),s.xy_apo(2),max(abs(s.f_roll(k))),max(abs(s.f_roll(k))./s.f_pitch(k)),max(rad2deg(s.alpha(k))), ...
        'VariableNames',{'wind_m_s','body_lift','cant1_deg','cant2_deg','cant3_deg','apogee_3dof_m','apogee_6dof_m','Vmax_3dof_m_s','Vmax_6dof_m_s','rail_exit_3dof_m_s','rail_exit_6dof_m_s', ...
        'x_apogee_3dof_m','x_apogee_6dof_m','y_apogee_6dof_m','roll_max_Hz','roll_over_pitch_freq_max','AoA_max_deg'})]; %#ok<AGROW>
end
writetable(T,'../results/compare_3dof_6dof.csv'); disp(T)
fprintf('roll inertia, ESTIMATE: %.3g kg m2 at liftoff, %.3g at burnout\n',s.Ix0,s.Ixb)
