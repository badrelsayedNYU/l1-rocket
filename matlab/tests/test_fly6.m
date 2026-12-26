% Checks of fly6.m against fly.m, conservation laws and a hand formula. Run with: runtests('matlab/tests')
% Every tolerance was fixed in the plan before the model was run.
here = fileparts(mfilename('fullpath')); addpath(fullfile(here,'..'));
d = jsondecode(fileread(fullfile(here,'..','..','design.json'))); mt = masses(d); mot = motor_read("H100W");
none = mot; none.F = 0*mot.F; none.mp = 0;                             % no thrust and constant mass, for the free-body tests

%% no wind, no cant: same flight as fly.m
p = fly(d,mt,mot,0); s = fly6(d,mt,mot,0);
assert(abs(s.apogee-p.apogee) < 0.1 && abs(s.Vmax-p.Vmax) < 0.01 && abs(s.vrail-p.vrail) < 0.01)
assert(numel(s.t) == numel(p.t) && max(abs(s.y(:,3)-p.y(:,2))) < 0.1)
assert(max(abs(s.pitch-rad2deg(p.y(:,5)))) < 0.05)
assert(max(abs(s.y(:,2))) < 1e-9 && max(abs(s.y(:,11))) < 1e-9)        % nothing pushes it sideways or rolls it

%% wind in the rail plane: same apogee as fly.m
for v = 2:2:10
    p = fly(d,mt,mot,v); s = fly6(d,mt,mot,v);
    assert(abs(s.apogee-p.apogee) < 0.5 && abs(s.xy_apo(1)-p.drift_apo) < 0.5)
end

%% turning the rail and the wind together turns the flight
s = fly6(d,mt,mot,[4 1]); q = fly6(d,mt,mot,[-1 4],struct('az_deg',90));
assert(abs(s.apogee-q.apogee) < 1e-6 && norm(q.xy_apo-[-s.xy_apo(2) s.xy_apo(1)]) < 1e-6)

%% free body: energy and angular momentum are conserved
y0 = [0 0 500 30 5 40 1 0 0 0 20 1 -0.5]';
s = fly6(d,mt,none,0,struct('free',struct('y0',y0,'tend',5,'aero',false)));
a = aero(d); xm = a.L+d.mmt.aft_overhang+d.motor_aft_overhang-none.L*500; md = sum(mt.mass_g)/1e3; mm = none.m0; xd = sum(mt.mass_g.*mt.x_mm)/sum(mt.mass_g);
xg = (md*xd+mm*xm)/(md+mm); m = md+mm;
Iy = sum(mt.mass_g/1e3.*(((mt.x_mm-xd)/1e3).^2+(mt.len_mm/1e3).^2/12)) + md*((xd-xg)/1e3)^2 + mm*(((xm-xg)/1e3)^2+none.L^2/12);
I = [s.Ix0 Iy Iy]; H = zeros(numel(s.t),3); w = s.y(:,11:13);
for i = 1:numel(s.t)
    q = s.y(i,7:10); v = q(2:4); L = I.*w(i,:);
    H(i,:) = L + 2*q(1)*cross(v,L) + 2*cross(v,cross(v,L));            % turned into ground axes
end
E = m*sum(s.y(:,4:6).^2,2)/2 + m*9.80665*s.y(:,3) + sum(w.^2.*I,2)/2; Er = sum(w.^2.*I,2)/2;
assert(max(abs(E/E(1)-1)) < 1e-6 && max(abs(Er/Er(1)-1)) < 1e-6)
assert(max(sqrt(sum((H-H(1,:)).^2,2)))/norm(H(1,:)) < 1e-6)

%% fixed cant at constant speed: steady roll rate from the hand formula
V = 100; f = d.fin; cant = 0.5; r = d.D/2e3; b = f.span/1e3; cr = f.root/1e3; ct = f.tip/1e3;
s = fly6(d,mt,none,0,struct('cant_deg',cant*[1 1 1],'free',struct('y0',[0 0 0 0 0 V sqrt(.5) 0 -sqrt(.5) 0 0 0 0]','tend',3,'gravity',false,'fixed_v',true)));
% exact integrals of c(xi)*xi and c(xi)*xi^2 for a trapezoid, with c = cr-(cr-ct)*(xi-r)/b
k = (cr-ct)/b; c0 = cr+k*r; J = @(n) c0*((r+b)^n-r^n)/n - k*((r+b)^(n+1)-r^(n+1))/(n+1);
tau = (r+b)/r; lam = ct/cr; as = asin((tau^2-1)/(tau^2+1));
Kf = ((tau+1)^2*pi^2/4/tau^2 + pi*(tau^2+1)^2/(tau*(tau-1))^2*as - 2*pi*(tau+1)/tau/(tau-1) + ((tau^2+1)*as/(tau*(tau-1)))^2 - 4*(tau+1)/tau/(tau-1)*as + 8/(tau-1)^2*log((tau^2+1)/2/tau))/pi^2;
Kd = 1 + ((tau-lam)/tau-(1-lam)/(tau-1)*log(tau))/((tau+1)*(tau-lam)/2-(1-lam)*(tau^3-1)/3/(tau-1));
want = V*deg2rad(cant)*J(2)/J(3)*Kf/Kd;
assert(want > 0 && abs(s.y(end,11)/want-1) < 0.01)

%% halving the time step barely moves the apogee
s = fly6(d,mt,mot,4); q = fly6(d,mt,mot,4,struct('dt',5e-4));
assert(abs(s.apogee-q.apogee) < 0.1)
