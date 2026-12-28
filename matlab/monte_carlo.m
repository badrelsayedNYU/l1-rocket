function R = monte_carlo(o)
% Monte Carlo flight study with fly6.m, body lift in the flight. In progress: the spreads marked GUESS below drive the answer.
% R = monte_carlo(struct(...)); every field of o is optional.
%   N        number of flights (default 1000)                 seed     random seed (default 1), same seed gives the same flights
%   wind     mean wind at the pad, m/s (default 4), along +x  rail     rail length, m (default design.json)
%   stop     'apogee' (default) or 'rail' for the rail exit only, which is all the wind limit needs
%   winds    wind speeds for the wind limit, m/s (default 0:0.25:8)
%   margin_min  stability margin that counts as safe, calibers (default 0.5)
%   shear, zref, ztop   wind = wind*(h/zref)^shear between zref and ztop, constant outside (default 1/7, 2 m, 300 m; GUESS)
%   sig      1-sigma spreads, all normal and cut off at 3 sigma:
%     thrust    0.067  fraction of thrust at every instant, burn time fixed (the certification ceiling on total impulse)
%     mass      0.02   fraction, one factor for all weighed and CAD parts together (GUESS)
%     allow     0.30   fraction, separately on the epoxy, paint and hardware allowances (GUESS)
%     drag      0.10   fraction of the drag coefficient (GUESS)
%     cant_deg  0.5    deg, each fin separately (GUESS)
%     tilt_deg  1      deg about the rail tilt of design.json (GUESS)       az_deg  10  deg, rail direction about downwind (GUESS)
%     gust      0.15   fraction of the pad wind, separately along and across it, frozen for the whole flight (GUESS)
%     cp_mm     0      mm on the centre of pressure, applied to the margins only and not to the flight
%   z        N x 14 standard normal draws to use instead of random ones (for one-at-a-time runs)
%   cp       CP in mm from the nose tip as a function of the angle of attack in rad, for the margins leaving the rail only and not for the flight
%            (default: Barrowman with body lift from aero.m; cp_table.m gives one from a CFD table)
% Columns of the draws: thrust, mass, 3 allowances, drag, 3 fin cants, rail tilt, rail direction, gust along, gust across, CP.
% Not varied: propellant mass, burn time, parachute and tumble drag, air density, wind direction with height, roll inertia.
here = fileparts(mfilename('fullpath')); d = jsondecode(fileread(fullfile(here,'..','design.json')));
p = struct('N',1000,'seed',1,'wind',4,'rail',d.rail.L_m,'stop','apogee','winds',(0:0.25:8)','margin_min',0.5,'shear',1/7,'zref',2,'ztop',300,'dt_free',5e-3,'z',[],'cp',[]);
p.sig = struct('thrust',0.067,'mass',0.02,'allow',0.30,'drag',0.10,'cant_deg',0.5,'tilt_deg',1,'az_deg',10,'gust',0.15,'cp_mm',0);
if nargin, f = fieldnames(o); else, f = {}; end
for i = 1:numel(f)
    if strcmp(f{i},'sig'), q = fieldnames(o.sig); for j = 1:numel(q), p.sig.(q{j}) = o.sig.(q{j}); end
    else, p.(f{i}) = o.(f{i}); end
end
sg = p.sig; mt = masses(d); mo = motor_read(d.motor); d.rail.L_m = p.rail; a = aero(d); D = d.D; if isempty(p.cp), p.cp = a.Xcp_alpha; end
if isempty(p.z), rng(p.seed,'twister'); Z = max(min(randn(p.N,14),3),-3); else, Z = p.z; end
N = size(Z,1); full = ~strcmp(p.stop,'rail');
ia = find(~cellfun(@isempty,strfind(cellstr(mt.item),'(allowance)'))); assert(numel(ia) == 3)
hg = unique([0 p.zref 3 4 6 8 10 13 16 20 25 30 40 50 60 80 100 125 150 200 250 p.ztop 5000]');
prof = (min(max(hg,p.zref),p.ztop)/p.zref).^p.shear;                   % wind over pad wind at each height
in = [1+sg.thrust*Z(:,1), 1+sg.mass*Z(:,2), 1+sg.allow*Z(:,3:5), 1+sg.drag*Z(:,6), sg.cant_deg*Z(:,7:9), d.rail.deg+sg.tilt_deg*Z(:,10), sg.az_deg*Z(:,11), p.wind*sg.gust*Z(:,12:13)];
out = nan(N,13); U0 = zeros(N,3);
for i = 1:N
    m = mo; m.F = mo.F*in(i,1); m.I = mo.I*in(i,1);
    e = mt; k = in(i,2)*ones(size(mt.mass_g)); k(ia) = in(i,3:5); e.mass_g = mt.mass_g.*k;
    W = [hg, p.wind*prof+in(i,12), in(i,13)+0*hg];
    s = fly6(d,e,m,W,struct('deg',in(i,10),'az_deg',in(i,11),'cant_deg',in(i,7:9),'body_lift',true,'cd_scale',in(i,6),'dt_free',p.dt_free,'stop',p.stop));
    U0(i,:) = [sind(in(i,10))*cosd(in(i,11)), sind(in(i,10))*sind(in(i,11)), cosd(in(i,10))];
    out(i,1:3) = [s.vrail, s.xcg_rail, s.y(s.krail,3)];
    if full
        k = s.t > s.trail & s.V >= s.vrail;                            % the fast part of the flight, after the rail
        [xy,td] = descend(d,s.mb,s.apogee,s.xy_apo,W);
        out(i,4:13) = [s.apogee, s.Vmax, min(s.margin(k))+sg.cp_mm*Z(i,14)/D, max(abs(s.f_roll(k))), s.xy_apo, xy, s.tapo, td];
    end
end
R.p = p; R.Z = Z; R.inputs = in; R.u0 = U0; R.vrail = out(:,1); R.xcg_rail = out(:,2); R.h_rail = out(:,3);
R.margin_at = @(wind,idx,cp_mm) railmargin(p,a,D,R,wind,idx,cp_mm);    % margins leaving the rail at any pad wind and CP spread, flights idx
R.limit_of = @(idx,cp_mm) windlimit(p,a,D,R,idx,cp_mm);               % wind limit table and safe wind from the same flights
R.pct = @pct;
R.margin_rail = R.margin_at(p.wind,(1:N)',sg.cp_mm);
[R.limit,R.safe_wind] = R.limit_of((1:N)',sg.cp_mm);
if full
    R.apogee = out(:,4); R.Vmax = out(:,5); R.margin_min = min(out(:,6),R.margin_rail); R.roll_max_Hz = out(:,7);
    R.xy_apo = out(:,8:9); R.xy_land = out(:,10:11); R.t_apogee = out(:,12); R.t_descent = out(:,13);
    if N > 2, R.ellipse = ellipse95(R.xy_land(:,1),R.xy_land(:,2)); end
end
end

function m = railmargin(p,a,D,R,wind,idx,cp_mm)
% Stability margin in calibers at the instant the forward button leaves the rail: the rocket still points along the rail and moves along it
% at the rail exit speed, and the wind there sets the angle of attack. Body lift moves the CP forward with that angle (aero.m).
Z = R.Z(idx,:); u = R.u0(idx,:); n = numel(idx);
w = [wind*(min(max(R.h_rail(idx),p.zref),p.ztop)/p.zref).^p.shear + wind*p.sig.gust*Z(:,12), wind*p.sig.gust*Z(:,13), zeros(n,1)];
vr = R.vrail(idx).*u - w; al = atan2(sqrt(sum(cross(u,vr,2).^2,2)), sum(u.*vr,2));
m = (arrayfun(p.cp,al) - R.xcg_rail(idx))/D + cp_mm*Z(:,14)/D;
end

function [T,safe] = windlimit(p,a,D,R,idx,cp_mm)
% Share of flights that keep the margin leaving the rail, against the pad wind. T rows: wind, share safe, 5th percentile and median margin.
% safe: the highest pad wind at which at least 95% of the flights are safe, linear between the wind steps (NaN if none, the last wind if all).
w = p.winds(:); T = zeros(numel(w),4);
for j = 1:numel(w)
    m = railmargin(p,a,D,R,w(j),idx,cp_mm); T(j,:) = [w(j), mean(m >= p.margin_min), pct(m,5), pct(m,50)];
end
j = find(T(:,2) < 0.95,1);
if isempty(j), safe = w(end); elseif j == 1, safe = NaN;
else, safe = w(j-1) + (w(j)-w(j-1))*(T(j-1,2)-0.95)/(T(j-1,2)-T(j,2)); end
end

function q = pct(x,pc)
% percentile with linear interpolation between the sorted values (the numpy default)
x = sort(x(:)); n = numel(x); r = 1+(n-1)*pc/100; i = floor(r); q = x(i) + (x(min(i+1,n))-x(i))*(r-i);
end
