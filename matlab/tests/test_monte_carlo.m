% Checks of the Monte Carlo study. Run with: runtests('matlab/tests')
here = fileparts(mfilename('fullpath')); addpath(fullfile(here,'..'));
d = jsondecode(fileread(fullfile(here,'..','..','design.json'))); mt = masses(d); mot = motor_read(d.motor); z0 = zeros(1,14);

%% the same seed gives the same flights, another seed does not
A = monte_carlo(struct('N',3)); B = monte_carlo(struct('N',3)); C = monte_carlo(struct('N',3,'seed',2));
assert(isequal(A.inputs,B.inputs) && isequal(A.apogee,B.apogee) && isequal(A.xy_land,B.xy_land) && isequal(A.limit,B.limit))
assert(~any(A.apogee == C.apogee))

%% no spread and constant wind: the fly6.m flight, and the landing drift of fly.m
R = monte_carlo(struct('z',z0,'shear',0)); s = fly6(d,mt,mot,4,struct('body_lift',true,'dt_free',5e-3)); p = fly(d,mt,mot,4);
assert(abs(R.apogee-s.apogee) < 1e-9 && abs(R.vrail-s.vrail) < 1e-12 && norm(R.xy_apo-s.xy_apo) < 1e-9)
[xy,t] = descend(d,p.mb,p.apogee,[0 0],[4 0]);
assert(abs(xy(1)-p.drift) < 1e-9 && abs(xy(2)) < 1e-12 && abs(t-p.tdesc) < 1e-9)
assert(abs(R.t_descent-(s.apogee-150)/p.Vt-150/p.Vd) < 1e-9 && abs(R.xy_land(1)-s.xy_apo(1)-4*R.t_descent) < 1e-9)

%% the 5 ms step after the rail gives the 1 ms flight
o = struct('body_lift',true,'cant_deg',[0.5 0.2 -0.3]); s = fly6(d,mt,mot,[4 1],o); o.dt_free = 5e-3; q = fly6(d,mt,mot,[4 1],o);
assert(abs(s.apogee-q.apogee) < 0.1 && norm(s.xy_apo-q.xy_apo) < 0.5 && s.vrail == q.vrail)

%% margin leaving the rail: the hand formula, and close to results/rail.csv, which ignores the rail tilt
R = monte_carlo(struct('z',z0,'shear',0,'stop','rail')); a = aero(d);
al = atan2(4*cosd(d.rail.deg), R.vrail-4*sind(d.rail.deg));
assert(abs(R.margin_rail-(a.Xcp_alpha(al)-R.xcg_rail)/d.D) < 1e-9)
assert(abs(R.margin_rail-(a.Xcp_alpha(atan(4/R.vrail))-R.xcg_rail)/d.D) < 0.02)
assert(abs(R.margin_at(6,1,0)-(a.Xcp_alpha(atan2(6*cosd(d.rail.deg),R.vrail-6*sind(d.rail.deg)))-R.xcg_rail)/d.D) < 1e-9)

%% wind limit: fewer safe flights in more wind, and one flight with no spread gives the wind where its margin is 0.5
A = monte_carlo(struct('N',200,'stop','rail')); R = monte_carlo(struct('z',z0,'shear',0,'stop','rail'));   % runtests gives each section its own variables
assert(all(diff(A.limit(:,2)) <= 0) && A.limit(1,2) == 1 && A.safe_wind > 0 && A.safe_wind < 8)
lo = 0; hi = 8; for i = 1:40, m = (lo+hi)/2; if R.margin_at(m,1,0) > 0.5, lo = m; else, hi = m; end, end
assert(abs(R.safe_wind-lo) <= 0.25)
B = monte_carlo(struct('N',200,'stop','rail','sig',struct('cp_mm',20)));
assert(B.safe_wind < A.safe_wind && isequal(B.vrail,A.vrail))

%% 95% ellipse of a known cloud
rng(2,'twister'); u = [3*randn(20000,1) randn(20000,1)]; c = cosd(30); s = sind(30); x = u(:,1)*c-u(:,2)*s+5; y = u(:,1)*s+u(:,2)*c-2;
e = ellipse95(x,y); k = sqrt(-2*log(0.05));
assert(abs(e.a/(3*k)-1) < 0.02 && abs(e.b/k-1) < 0.02 && abs(e.angle_deg-30) < 1 && abs(e.inside-0.95) < 0.005 && abs(e.cx-5) < 0.1 && abs(e.cy+2) < 0.1)

%% CP from a table: rows are picked by mesh, model and roll, the CP is linear between them and held outside, and the margin follows it
f = [tempname '.csv']; h = fopen(f,'w'); fprintf(h,'# a comment line, with commas\n# another\nalpha_deg,roll_deg,V_m_s,N_N,M_nose_Nm,Xcp_mm,mesh,turbulence_model\n');
rows = {0,0,0,0,NaN,'medium','k-omega SST'; 8,0,2,-1.72,860,'medium','k-omega SST'; 4,0,1,-0.88,880,'medium','k-omega SST'; 16,0,5,-4.1,820,'medium','k-omega SST'
        8,60,2,-1.7,850,'medium','k-omega SST'; 8,0,2,-1.716,858,'fine','k-omega SST'; 8,0,2,-1.74,870,'medium','Transition SST'};
for i = 1:size(rows,1), r = rows(i,:); fprintf(h,'%g,%g,16.83,%g,%g,%s,%s,%s\n',r{1:4},strrep(num2str(r{5}),'NaN',''),r{6:7}); end, fclose(h);
c = cp_table(f,'medium','k-omega SST'); c1 = cp_table(f,'fine','k-omega SST'); assert(c1.Xcp(0.3) == 858 && isequal(c1.Xcp([0 1]),[858 858]))   % one row: constant
none = false; try, cp_table(f,'coarse','k-omega SST'); catch, none = true; end, assert(none)                  % a mesh with no rows is refused
g = strrep(fileread(f),'-1.72,860','-1.72,866'); h = fopen(f,'w'); fprintf(h,'%s',g); fclose(h);
bad = false; try, cp_table(f,'medium','k-omega SST'); catch, bad = true; end, delete(f), assert(bad)          % an Xcp that does not match -M/N is refused
assert(isequal(c.alpha_deg,[4;8;16]) && isequal(c.Xcp_mm,[880;860;820]) && numel(c.all.alpha_deg) == 7 && isnan(c.all.Xcp_mm(1)))
assert(abs(c.Xcp(6*pi/180)-870) < 1e-9 && abs(c.Xcp(12*pi/180)-840) < 1e-9 && c.Xcp(0) == 880 && c.Xcp(0.5) == 820 && c.Xcp(-8*pi/180) == 860)
a = aero(d);
R = monte_carlo(struct('z',z0,'stop','rail')); S = monte_carlo(struct('z',z0,'stop','rail','cp',@(al) a.Xcp_alpha(al)-10));
assert(abs(S.margin_at(4,1,0)-(R.margin_at(4,1,0)-10/d.D)) < 1e-12 && S.safe_wind < R.safe_wind && isequal(S.vrail,R.vrail))
T = monte_carlo(struct('z',z0,'stop','rail','cp',c.Xcp)); assert(abs(T.margin_at(0,1,0)-(880-T.xcg_rail)/d.D) < 1e-12)
