function s = fly6(d, mt, mot, wind, opt)
% 6-DOF rigid-body flight with RK4, from ignition to apogee. In progress: checked against fly.m and hand formulas, not against a flight.
%
% Axes: x downwind (the side the rail tilts to), y across, z up; origin at the rail foot. The body x axis points out of the nose.
% State y = [x y z  vx vy vz  q0 q1 q2 q3  p q r]: m, m/s, body-to-ground quaternion, body rates in rad/s.
% wind: m/s along x (scalar), [wx wy], or a table with rows [height_m wx wy], linear between rows and constant outside them.
% opt (all optional):
%   deg, az_deg   rail tilt from the vertical (default design.json) and its direction from x (default 0), deg
%   cant_deg      cant of each fin, deg, positive rolls the rocket nose-forward right-handed (default zeros)
%   body_lift     true adds the Galejs body lift to the flight (default false, as in fly.m)
%   dt            time step, s (default 1e-3, as in fly.m)
%   dt_free       time step once off the rail, s (default dt)
%   cd_scale      factor on the drag coefficient (default 1)
%   stop          'apogee' (default) or 'rail', which ends the flight as the rocket leaves the rail
%   free          for tests: struct with y0 (13x1, starts off the rail), tend (s), and flags aero, gravity, fixed_v
%
% Same aerodynamics as fly.m (aero.m), applied in the plane of the total angle of attack. Added here: roll from fin cant and roll damping
% (Barrowman strip theory), and the side force of uneven cant. Assumptions: rigid, mass symmetric about the axis, no Magnus force,
% the change of inertia with time enters only through jet damping, wind does not act on the rail, no rail friction or tip-off.
if nargin < 5, opt = struct(); end
g = @(n,v) getopt(opt,n,v);
a = aero(d); f = d.fin; n = f.n; A = a.A; D = a.D; dt = g('dt',1e-3); dtf = g('dt_free',dt); cds = g('cd_scale',1); lift = g('body_lift',false);
deg = deg2rad(g('deg',d.rail.deg)); az = deg2rad(g('az_deg',0)); cant = deg2rad(g('cant_deg',zeros(1,n))); cant = cant(:)';
torail = strcmp(g('stop','apogee'),'rail'); free = g('free',[]); aeroon = true; gee = 9.80665; fixv = false; tend = inf;
if ~isempty(free)
    aeroon = getopt(free,'aero',true); gee = gee*getopt(free,'gravity',true); fixv = getopt(free,'fixed_v',false); tend = free.tend;
end
% masses, CG and pitch inertia exactly as in fly.m
xm = a.L + d.mmt.aft_overhang + d.motor_aft_overhang - mot.L*500;     % motor CG, mm
md = sum(mt.mass_g)/1e3; xd = sum(mt.mass_g.*mt.x_mm)/sum(mt.mass_g);
Id = sum(mt.mass_g/1e3.*(((mt.x_mm-xd)/1e3).^2 + (mt.len_mm/1e3).^2/12));
cg = @(mm) (md*xd+mm*xm)/(md+mm);
s.m0 = md+mot.m0; s.mb = md+mot.m0-mot.mp; s.a = a;
% fin geometry for roll: chord c(xi) at radius xi, in m
r = D/2; b = f.span/1e3; cr = f.root/1e3; ct = f.tip/1e3; Af = (cr+ct)/2*b;
c2 = integral(@(x) (cr-(cr-ct)*(x-r)/b).*x.^2, r, r+b);               % integral of c xi^2, m^4
rf = r + b/3*(cr+2*ct)/(cr+ct);                                       % radius of the mean aerodynamic chord, m
K = 1 + r/(b+r); CN1 = 2/n*a.CNa(2)/K;                                % one fin's normal force slope on the body area, no body interference
[Kf,Kd] = rollfactors((b+r)/r, ct/cr);
Clf = n*CN1*rf/D*Kf;                                                  % roll moment per rad of mean cant
Cld = n*CN1*(A/Af)*c2*Kd/(A*D);                                       % roll damping: moment = Q A D Cld p/V (strip slope is CN1*A/Af on the fin's own area)
ph = 2*pi*(0:n-1)/n; et = [-sin(ph); cos(ph)];                        % direction of each fin's normal in the body y-z plane
Fcy = CN1*K*(et*cant(:)); dmean = mean(cant);                         % net side force coefficient of uneven cant, and the cant that drives roll
[Ixd,Ixm] = rollinertia(mt,d,a,c2);
KB = 1.1*a.Ap/(A*1e6);                                                % Galejs body lift
W = windtable(wind);
s.Ix0 = Ixd+Ixm*mot.m0; s.Ixb = Ixd+Ixm*(mot.m0-mot.mp); s.Clf = Clf; s.Cld = Cld; s.p_per_V = Clf*dmean/Cld;
% start on the rail: body x along it, body y horizontal
u0 = [sin(deg)*cos(az); sin(deg)*sin(az); cos(deg)]; e2 = [-sin(az); cos(az); 0];
y = [zeros(6,1); dcm2q([u0 e2 cross(u0,e2)]); zeros(3,1)]; off = false;
if ~isempty(free), y = free.y0(:); off = true; end
travel = d.rail.L_m - 0.05 - (a.L-d.rail_button_x(1))/1e3;            % guidance ends when the forward button leaves, as in fly.m
nmax = ceil(60/dt); T = zeros(nmax,1); Y = zeros(nmax,13); X = zeros(nmax,8); k = 0; t = 0;
while k < nmax
    [dy,e] = rhs(t,y); k = k+1; T(k) = t; Y(k,:) = y'; X(k,:) = e;
    if ~off && norm(y(1:3)) >= travel
        off = true; s.vrail = norm(y(4:6)); s.trail = t; s.krail = k;
        s.xcg_rail = cg(mass(t)-md); s.stabrail = (a.Xcp-s.xcg_rail)/d.D;
        if torail, break, end
    end
    if t >= tend-dt/2 || (isempty(free) && t > mot.tb && y(6) < 0), break, end
    st = dt; if off, st = dtf; end                                    % not h: rhs shares its variables with this function
    k1 = dy; k2 = rhs(t+st/2,y+st/2*k1); k3 = rhs(t+st/2,y+st/2*k2); k4 = rhs(t+st,y+st*k3);
    y = y + st/6*(k1+2*k2+2*k3+k4); y(7:10) = y(7:10)/norm(y(7:10)); t = t+st;
end
T = T(1:k); Y = Y(1:k,:); X = X(1:k,:); s.t = T; s.y = Y;
s.V = X(:,1); s.M = X(:,2); s.acc = X(:,3); s.alpha = X(:,4); s.q = X(:,5);
s.margin = X(:,6);                                                    % calibers, with body lift at the angle of attack
s.f_pitch = X(:,7); s.f_roll = Y(:,11)/2/pi;                          % Hz: pitch natural frequency, roll rate
s.Ixy = X(:,8);                                                       % roll over pitch inertia
s.apogee = Y(end,3); s.tapo = T(end); s.xy_apo = Y(end,1:2); s.Vmax = max(sqrt(sum(Y(:,4:6).^2,2))); s.Mmax = max(s.M);
u = [Y(:,7).^2+Y(:,8).^2-Y(:,9).^2-Y(:,10).^2, 2*(Y(:,8).*Y(:,9)+Y(:,7).*Y(:,10)), 2*(Y(:,8).*Y(:,10)-Y(:,7).*Y(:,9))];
s.u = u; s.pitch = atan2d(u(:,3), u(:,1)*cos(az)+u(:,2)*sin(az));     % deg from the horizontal in the rail plane, as fly.m

    function m = mass(t)
        m = md+mot.m0-mot.mp*interp1(mot.t,mot.cumI,min(t,mot.tb));
    end
    function [dy,e] = rhs(t,y)
        m = mass(t); F = 0; if t < mot.tb, F = interp1(mot.t,mot.F,t); end
        h = d.site.elev_m+y(3); Tk = d.site.T_C+273.15-0.0065*y(3); P = 101325*(1-2.25577e-5*h)^5.25588;
        rho = P/287.05/Tk; c = sqrt(1.4*287.05*Tk); mu = 1.458e-6*Tk^1.5/(Tk+110.4);
        R = q2dcm(y(7:10)); w = y(11:13); vr = y(4:6); if off, vr = vr - windat(W,y(3)); end
        vb = R'*vr; V = norm(vb); Q = rho*V^2/2; M = V/c; vt = norm(vb(2:3));
        al = 0; if V > 0.5, al = atan2(vt,vb(1)); end
        xg = cg(m-md); Fb = [F;0;0]; Mb = zeros(3,1);
        if aeroon
            et2 = [0;0]; if vt > 0, et2 = -vb(2:3)/vt; end            % the normal force pushes against the sideways part of the wind
            N = Q*A*a.CN*sin(al)*min(1,cos(al)); B = 0; if lift, B = Q*A*KB*sin(al)^2; end
            Fb = Fb - Q*A*cds*a.CD(M,V,rho,mu,t<mot.tb)*vb/max(V,1e-6) + [0; (N+B)*et2 + Q*A*Fcy];
            S = N*(a.Xcp-xg)*et2 + B*(a.Xp-xg)*et2 + Q*A*Fcy*(a.X(2)-xg); S = S/1e3;      % side force times its arm aft of the CG
            Mb = [Q*A*D*Clf*dmean - rho*V/2*A*D*Cld*w(1); S(2); -S(1)];
            Mb(2:3) = Mb(2:3) - rho*V/2*A*sum(a.CNa.*((a.X-xg)/1e3).^2)*w(2:3);
        end
        Mb(2:3) = Mb(2:3) - F/(mot.I/mot.mp)*((a.L-xg)/1e3)^2*w(2:3);  % jet damping
        Iy = Id + md*((xd-xg)/1e3)^2 + (m-md)*(((xm-xg)/1e3)^2 + mot.L^2/12); Ix = Ixd + Ixm*(m-md);
        Fg = R*Fb - [0;0;m*gee];
        if ~off
            ax = max(Fg'*u0,0)*(t<mot.tb | y(6)>0); dy = [y(4:6); ax*u0/m; zeros(7,1)];
        else
            I = [Ix;Iy;Iy]; acc = Fg/m*(~fixv);
            dy = [y(4:6); acc; qdot(y(7:10),w); (Mb - cross(w,I.*w))./I];
        end
        e = [V, M, norm(dy(4:6)), al, Q, (a.Xcp_alpha(al)-xg)/d.D, sqrt(max(Q*A*a.CN*(a.Xcp-xg)/1e3/Iy,0))/2/pi, Ix/Iy];
    end
end

function v = getopt(o,n,v), if isfield(o,n), v = o.(n); end, end

function W = windtable(w)
if isscalar(w), W = [0 w 0]; elseif numel(w) == 2, W = [0 w(1) w(2)]; else, W = w; end
end
function v = windat(W,h)
if size(W,1) == 1, v = [W(2);W(3);0]; else, v = [interp1(W(:,1),W(:,2:3),min(max(h,W(1,1)),W(end,1)))'; 0]; end
end

function R = q2dcm(q)
a = q(1); b = q(2); c = q(3); d = q(4);
R = [a^2+b^2-c^2-d^2, 2*(b*c-a*d), 2*(b*d+a*c); 2*(b*c+a*d), a^2-b^2+c^2-d^2, 2*(c*d-a*b); 2*(b*d-a*c), 2*(c*d+a*b), a^2-b^2-c^2+d^2];
end
function q = dcm2q(R)
% largest-component form, safe at any attitude
v = [trace(R), R(1,1), R(2,2), R(3,3)]; [~,i] = max(v);
switch i
    case 1, q = [1+v(1); R(3,2)-R(2,3); R(1,3)-R(3,1); R(2,1)-R(1,2)];
    case 2, q = [R(3,2)-R(2,3); 1+2*v(2)-v(1); R(1,2)+R(2,1); R(1,3)+R(3,1)];
    case 3, q = [R(1,3)-R(3,1); R(1,2)+R(2,1); 1+2*v(3)-v(1); R(2,3)+R(3,2)];
    case 4, q = [R(2,1)-R(1,2); R(1,3)+R(3,1); R(2,3)+R(3,2); 1+2*v(4)-v(1)];
end
q = q/norm(q);
end
function dq = qdot(q,w)
dq = 0.5*[-q(2)*w(1)-q(3)*w(2)-q(4)*w(3); q(1)*w(1)+q(3)*w(3)-q(4)*w(2); q(1)*w(2)+q(4)*w(1)-q(2)*w(3); q(1)*w(3)+q(2)*w(2)-q(3)*w(1)];
end

function [Kf,Kd] = rollfactors(t,l)
% fin-body interference on roll forcing and roll damping (Barrowman), t = (span+r)/r, l = tip/root
as = asin((t^2-1)/(t^2+1)); k = (t^2+1)^2/(t^2*(t-1)^2); j = (t+1)/(t*(t-1));
Kf = (pi^2/4*(t+1)^2/t^2 + pi*k*as - 2*pi*j + k*as^2 - 4*j*as + 8/(t-1)^2*log((t^2+1)/(2*t)))/pi^2;
Kd = 1 + ((t-l)/t-(1-l)/(t-1)*log(t))/((t+1)*(t-l)/2-(1-l)*(t^3-1)/(3*(t-1)));
end

function [Ixd,Ixm] = rollinertia(mt,d,a,c2)
% Roll inertia of the dry rocket, kg m2, and per kg of motor. ESTIMATE: the CAD export has no roll inertia, so each part gets a radius
% of gyration. Skin parts sit at the tube's mean radius, the nose is a thin von Karman shell, the fins are flat plates, the rest is packed inside.
R = d.D/2e3; Ri = d.tube_ID/2e3; Rm = (R+Ri)/2; name = cellstr(mt.item); m = mt.mass_g/1e3; k2 = zeros(size(m));
x = linspace(0,1,2001); th = acos(1-2*x); rn = R*sqrt(max(th-sin(2*th)/2,0)/pi);      % nose radius along its length
for i = 1:numel(k2)
    q = name{i};
    if startsWith(q,'Nose'), k2(i) = trapz(x,rn.^3)/trapz(x,rn);
    elseif startsWith(q,{'Payload','Booster','Switch','Primer','Fin_Can'}), k2(i) = Rm^2;
    elseif startsWith(q,{'Motor_Tube','Retainer'}), k2(i) = (d.mmt.OD/2e3)^2;
    elseif startsWith(q,{'AvBay_Coupler','Epoxy'}), k2(i) = (d.coupler.OD/2e3)^2;
    elseif startsWith(q,'Rail_Button'), k2(i) = R^2;
    else, k2(i) = Ri^2/2;                                             % spread evenly over the inside of the tube
    end
end
mf = 1050*d.fin.t/1e3*a.Sf/2;                        % exposed fins at the CAD's ABS density, kg
i = startsWith(name,'Fin_Can');
Ixd = sum(m.*k2) - mf*Rm^2*any(i) + d.fin.n*1050*d.fin.t/1e3*c2;      % move the fins' share of the fin can out to where it is
Ixm = (0.0381/2)^2/2;                                                 % motor as a uniform cylinder of its case diameter
end
