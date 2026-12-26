% Monte Carlo flight study with fly6.m (in progress). Writes ../results/mc_flights.csv, mc_summary.csv, mc_wind_limit.csv and mc_sensitivity.csv.
% Seed 1, so a rerun gives the same files. Set mcN before running to change the number of flights (default 1000, must be even).
cd(fileparts(mfilename('fullpath'))); Rr = '../results/'; t0 = tic; if ~exist('mcN','var'), mcN = 1000; end
R = monte_carlo(struct('N',mcN));                                      % whole flights, 4 m/s at the pad, 1.83 m rail
L = monte_carlo(struct('N',mcN,'rail',2.44,'stop','rail'));            % the longer rail changes only the rail exit
N = mcN; all = (1:N)'; half = (1:N/2)'; e = R.ellipse; rng_m = sqrt(sum(R.xy_land.^2,2)); st = @(x,q) R.pct(x,q);
csvout([Rr 'mc_flights.csv'], {'flight','thrust_factor','mass_factor','epoxy_factor','paint_factor','hardware_factor','drag_factor','cant1_deg','cant2_deg','cant3_deg', ...
    'rail_tilt_deg','rail_direction_deg','gust_along_m_s','gust_across_m_s','rail_exit_m_s','margin_rail_cal','margin_min_cal','apogee_m','Vmax_m_s','roll_max_Hz', ...
    'x_apogee_m','y_apogee_m','x_landing_m','y_landing_m','descent_s'}, ...
    [all R.inputs R.vrail R.margin_rail R.margin_min R.apogee R.Vmax R.roll_max_Hz R.xy_apo R.xy_land R.t_descent]);
csvout([Rr 'mc_wind_limit.csv'], {'rail_m','wind_m_s','share_safe','margin_p5_cal','margin_median_cal'}, [R.p.rail+0*R.limit(:,1) R.limit; L.p.rail+0*L.limit(:,1) L.limit]);
% one input at a time, one sigma each way, the rest at their design values
G = {1,2,3:5,6,7,10,11,12,13}; Gn = {'thrust','mass','allowances','drag','cant_fin1','rail_tilt','rail_direction','gust_along','gust_across'};
Z = zeros(1+2*numel(G),14); for i = 1:numel(G), Z(2*i,G{i}) = 1; Z(2*i+1,G{i}) = -1; end
S = monte_carlo(struct('z',Z)); C = monte_carlo(struct('z',zeros(1,14),'shear',0));
f = fopen([Rr 'mc_sensitivity.csv'],'w'); fprintf(f,'input,sigmas,apogee_m,rail_exit_m_s,margin_rail_cal,x_landing_m,y_landing_m\n');
for i = 1:size(Z,1)
    n = 'design'; sgn = 0; if i > 1, n = Gn{floor(i/2)}; sgn = 1-2*mod(i,2); end
    fprintf(f,'%s,%d,%.6g,%.6g,%.6g,%.6g,%.6g\n',n,sgn,S.apogee(i),S.vrail(i),S.margin_rail(i),S.xy_land(i,1),S.xy_land(i,2));
end
fclose(f);
% pad wind at which the design rocket, with no spread, is just at the margin
lo = 0; hi = 12; for i = 1:40, m = (lo+hi)/2; if S.margin_at(m,1,0) > R.p.margin_min, lo = m; else, hi = m; end, end
[~,safe_half] = R.limit_of(half,0); [~,s10] = R.limit_of(all,10); [~,s20] = R.limit_of(all,20); [~,l10] = L.limit_of(all,10); [~,l20] = L.limit_of(all,20);
q = {'flights',N; 'seed',R.p.seed; 'wind_pad_m_s',R.p.wind; 'margin_safe_cal',R.p.margin_min
    'apogee_mean_m',mean(R.apogee); 'apogee_sd_m',std(R.apogee); 'apogee_p5_m',st(R.apogee,5); 'apogee_p50_m',st(R.apogee,50); 'apogee_p95_m',st(R.apogee,95); 'apogee_min_m',min(R.apogee); 'apogee_max_m',max(R.apogee)
    'Vmax_mean_m_s',mean(R.Vmax); 'Vmax_p95_m_s',st(R.Vmax,95); 'Vmax_max_m_s',max(R.Vmax); 'rail_exit_mean_m_s',mean(R.vrail); 'rail_exit_p5_m_s',st(R.vrail,5)
    'margin_rail_mean_cal',mean(R.margin_rail); 'margin_rail_p5_cal',st(R.margin_rail,5); 'margin_rail_min_cal',min(R.margin_rail); 'share_safe_at_pad_wind',mean(R.margin_rail >= R.p.margin_min)
    'margin_min_p5_cal',st(R.margin_min,5); 'margin_min_min_cal',min(R.margin_min); 'share_min_margin_at_rail',mean(R.margin_min == R.margin_rail); 'roll_max_p95_Hz',st(R.roll_max_Hz,95)
    'landing_x_mean_m',e.cx; 'landing_y_mean_m',e.cy; 'ellipse95_half_long_m',e.a; 'ellipse95_half_short_m',e.b; 'ellipse95_angle_deg',e.angle_deg; 'ellipse95_share_inside',e.inside
    'landing_range_p50_m',st(rng_m,50); 'landing_range_p95_m',st(rng_m,95); 'landing_range_max_m',max(rng_m)
    'safe_wind_rail_1p83_m_s',R.safe_wind; 'safe_wind_rail_2p44_m_s',L.safe_wind; 'safe_wind_rail_1p83_cp10mm_m_s',s10; 'safe_wind_rail_1p83_cp20mm_m_s',s20; 'safe_wind_rail_2p44_cp10mm_m_s',l10; 'safe_wind_rail_2p44_cp20mm_m_s',l20
    'design_wind_at_margin_m_s',lo; 'design_apogee_m',S.apogee(1); 'design_x_landing_m',S.xy_land(1,1); 'design_x_landing_constant_wind_m',C.xy_land(1,1)
    'half_sample_apogee_mean_m',mean(R.apogee(half)); 'half_sample_safe_wind_m_s',safe_half};
f = fopen([Rr 'mc_summary.csv'],'w'); fprintf(f,'quantity,value\n'); for i = 1:size(q,1), fprintf(f,'%s,%.6g\n',q{i,1},q{i,2}); end, fclose(f);
for i = 1:size(q,1), fprintf('%-36s %.6g\n',q{i,1},q{i,2}); end
fprintf('%d flights in %.0f s\n',N,toc(t0))
