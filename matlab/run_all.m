% Regenerates every MATLAB result in ../results from design.json and the CAD masses.
cd(fileparts(mfilename('fullpath'))); d = jsondecode(fileread('../design.json')); mt = masses(d); R = '../results/';
writetable(mt, [R 'mass_table.csv']);
G = 2.3e9/(2*1.35); Vf = flutter(d, G, d.site.elev_m+300);
% motors
r = table();
for m = ["H100W" "H123W" "H135W" "H169WS" "H219T" "H130W" "I140W"]
    mo = motor_read(m); s = fly(d,mt,mo,0);
    r = [r; table(m,mo.d*1e3,mo.I,mo.mp*1e3,s.m0*1e3,s.mb*1e3,s.a.Xcp,s.xcg0,s.xcgb,s.stab0,s.stabrail,s.stabb,s.TW,s.vrail,s.Vmax,s.Mmax,s.amax,s.qmax/1e3,s.apogee,s.apogee/.3048,s.delay,s.Vt,s.Vd,Vf/s.Vmax,(s.a.Xcp_alpha(atan(4/s.vrail))-(s.a.Xcp-s.stabrail*d.D))/d.D, ...
        'VariableNames',{'motor','dia_mm','impulse_Ns','prop_g','liftoff_g','burnout_g','CP_mm','CG_liftoff_mm','CG_burnout_mm','stab_liftoff_cal','stab_rail_exit_cal','stab_burnout_cal','thrust_to_weight','rail_exit_m_s','Vmax_m_s','Mach_max','accel_max_g','q_max_kPa','apogee_m','apogee_ft','delay_s','tumble_m_s','descent_m_s','flutter_margin','stab_wind4_cal'})]; %#ok<AGROW>
end
writetable(r, [R 'motors.csv']); disp(r(:,[1 5 10 14 15 19 20 21 23]))
% baseline time history
mo = motor_read("H100W"); s = fly(d,mt,mo,0); k = [1:20:numel(s.t) numel(s.t)];
writetable(table(s.t(k),s.y(k,1),s.y(k,2),s.V(k),s.M(k),s.acc(k)/9.80665,rad2deg(s.y(k,5)),'VariableNames',{'t_s','x_m','z_m','V_m_s','Mach','accel_g','pitch_deg'}), [R 'flight_H100W.csv']);
% wind, mass and drag sensitivity
w = table();
for v = 0:2:10
    q = fly(d,mt,mo,v); w = [w; table(v,q.apogee,q.Vapo,rad2deg(atan(v/q.vrail)),q.drift_apo,q.drift_apo+q.drift,q.drift_apo+q.drift_open,q.tdesc,'VariableNames',{'wind_m_s','apogee_m','V_apogee_m_s','AoA_rail_exit_deg','x_apogee_m','x_landing_m','x_landing_chute_at_apogee_m','descent_s'})]; %#ok<AGROW>
end
writetable(w, [R 'wind.csv']); disp(w)
c = table();
for dm = -100:50:200
    e = mt; e.mass_g = e.mass_g*(1+dm/sum(mt.mass_g)); q = fly(d,e,mo,0);
    c = [c; table("dry mass "+dm+" g",q.apogee,q.delay,'VariableNames',{'change','apogee_m','delay_s'})]; %#ok<AGROW>
end
for f = [20 60 150]
    e = d; e.finish_um = f; q = fly(e,mt,mo,0); c = [c; table("finish "+f+" um",q.apogee,q.delay,'VariableNames',{'change','apogee_m','delay_s'})]; %#ok<AGROW>
end
writetable(c, [R 'sensitivity.csv']); disp(c)
% drag coefficient and flutter curves
M = (0.05:0.01:0.85)'; a = aero(d); V = M*340.3;
CDon = arrayfun(@(m) a.CD(m,m*340.3,1.21,1.8e-5,true),M); CDoff = arrayfun(@(m) a.CD(m,m*340.3,1.21,1.8e-5,false),M);
writetable(table(M,CDon,CDoff), [R 'drag.csv']);
t = (2.5:.25:6)'; vf = arrayfun(@(x) flutter(setfield(d,'fin',setfield(d.fin,'t',x)),G,d.site.elev_m+300),t); %#ok<SFLD>
writetable(table(t,vf,'VariableNames',{'t_mm','V_flutter_m_s'}), [R 'flutter_tn4197.csv']);
% rail length and crosswind: angle of attack as the forward button leaves the rail, and the margin there with body lift included
a = s.a; S = jsondecode(fileread('../out/stations.json')); g0 = 9.80665; rl = table();
for L = [1.83 2.44]
    e = d; e.rail.L_m = L; q = fly(e,mt,mo,0); xg = a.Xcp-q.stabrail*d.D;
    for v = 0:2:8
        al = atan(v/q.vrail); rl = [rl; table(L,q.vrail,v,rad2deg(al),(a.Xcp_alpha(al)-xg)/d.D,'VariableNames',{'rail_m','rail_exit_m_s','wind_m_s','AoA_deg','margin_cal'})]; %#ok<AGROW>
    end
end
writetable(rl, [R 'rail.csv']); disp(rl)
% ejection delay: speed and height when the charge fires, for each delay the 14 s grain can be drilled to
q = fly(d,mt,mo,0,struct('tpast',mo.tb+14.5)); dl = (6:2:14)';
ej = table(dl,interp1(q.t,q.V,mo.tb+dl),interp1(q.t,q.y(:,2),mo.tb+dl),'VariableNames',{'delay_s','speed_m_s','height_m'});
writetable(ej, [R 'ejection.csv']); disp(ej)
% recovery and structure checks
Sc = pi/4*((d.chute.D_in*0.0254)^2-(d.chute.spill_mm/1e3)^2); Ai = pi/4*(d.tube_ID/1e3)^2; P15 = 15*6894.76;
Lbay = (S.LT-d.mmt.L)-(S.x_cpl+d.coupler.L/2+3);                    % aft lid of the avionics bay to the front of the motor tube, mm
Vbay = Ai*Lbay/1e3; i = find(s.t > mo.tb,1); Dco = s.q(i)*a.A*a.CD(s.M(i),s.V(i),1.21,1.8e-5,false);
mup = sum(mt.mass_g(mt.x_mm < S.x_cpl+d.coupler.L/2+12))/1e3;        % everything forward of the separation joint
Vav = pi/4*d.coupler.ID^2*d.coupler.L/1e3;                           % avionics bay, cm3
ck = table(["landing_energy_J";"landing_energy_no_chute_J";"chute_opening_drag_N";"shock_cord_to_body_length";"chute_bay_length_mm";"chute_bay_volume_cm3"; ...
    "black_powder_for_15psi_g";"ejection_force_15psi_N";"motor_ejection_force_15psi_N";"forward_section_mass_g";"drag_separation_pull_N";"avbay_volume_cm3"; ...
    "avbay_vent_area_mm2";"avbay_vent_area_rule_mm2";"thrust_peak_N";"accel_max_g"], ...
    [s.mb*s.Vd^2/2; s.mb*s.Vt^2/2; 0.6*s.Vt^2*Sc*d.chute.Cd; 15*0.3048/(a.L/1e3); Lbay; Vbay*1e6; ...
    P15*Vbay/(22.16*5.38032*3307/1.8)*1e3; P15*Ai; P15*pi/4*0.0381^2; mup*1e3; mup*Dco/s.mb; Vav; ...
    3*pi*1.0^2; Vav/16.387/100*pi/4*6.35^2; max(mo.F); s.amax], 'VariableNames',{'quantity','value'});
writetable(ck, [R 'checks.csv']); disp(ck)
% checks: launch mass closes, energy bound on apogee, terminal descent balance
assert(abs(s.m0*1e3-(sum(mt.mass_g)+mo.m0*1e3)) < 1e-6)
vac = (mo.I/(s.m0-mo.mp/2)-9.81*mo.tb)^2/2/9.81+(mo.I/(s.m0-mo.mp/2)-9.81*mo.tb)*mo.tb/2; assert(s.apogee < vac), fprintf('drag-free apogee %.0f m, with drag %.0f m, TN 4197 %.0f m/s\n',vac,s.apogee,Vf)
