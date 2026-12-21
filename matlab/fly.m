function s = fly(d, mt, mot, wind, opt)
% Planar 3-DOF flight (x, z, pitch) with RK4. mt = dry mass table; wind in m/s; opt.deg overrides rail tilt.
% opt.tpast (s) keeps the flight going past apogee to that time, for the ejection-delay check.
a = aero(d); deg = d.rail.deg; if nargin>4 && isfield(opt,'deg'), deg = opt.deg; end
tpast = 0; if nargin>4 && isfield(opt,'tpast'), tpast = opt.tpast; end
xm = a.L + d.mmt.aft_overhang + d.motor_aft_overhang - mot.L*500;     % motor CG, mm
md = sum(mt.mass_g)/1e3; xd = sum(mt.mass_g.*mt.x_mm)/sum(mt.mass_g);
Id = sum(mt.mass_g/1e3.*(((mt.x_mm-xd)/1e3).^2 + (mt.len_mm/1e3).^2/12));
s.m0 = md+mot.m0; s.mb = md+mot.m0-mot.mp; s.a = a;
cg = @(mm) (md*xd+mm*xm)/(md+mm);
s.xcg0 = cg(mot.m0); s.xcgb = cg(mot.m0-mot.mp);
s.stab0 = (a.Xcp-s.xcg0)/d.D; s.stabb = (a.Xcp-s.xcgb)/d.D;
th0 = deg2rad(90-deg); y = [0 0 0 0 th0 0]'; dt = 1e-3; t = 0; off = false;
% guidance ends when the forward button leaves the rail (rocket sits 0.05 m above the rail foot)
travel = d.rail.L_m - 0.05 - (a.L-d.rail_button_x(1))/1e3; n = 60000; T = zeros(n,1); Y = zeros(n,6); X = zeros(n,5); k = 0;
while k < n
    [dy,e] = rhs(t,y); k = k+1; T(k) = t; Y(k,:) = y'; X(k,:) = e;
    if ~off && hypot(y(1),y(2)) >= travel
        off = true; s.vrail = hypot(y(3),y(4));
        m = mass(t); s.stabrail = (a.Xcp-cg(m-md))/d.D;
    end
    if t > mot.tb && y(4) < 0 && t >= tpast, break, end
    k1 = dy; k2 = rhs(t+dt/2,y+dt/2*k1); k3 = rhs(t+dt/2,y+dt/2*k2); k4 = rhs(t+dt,y+dt*k3);
    y = y + dt/6*(k1+2*k2+2*k3+k4); t = t+dt;
end
T = T(1:k); Y = Y(1:k,:); X = X(1:k,:); s.t = T; s.y = Y; s.V = X(:,1); s.M = X(:,2); s.acc = X(:,3); s.alpha = X(:,4); s.q = X(:,5);
s.apogee = Y(end,2); s.tapo = T(end); s.Vmax = max(hypot(Y(:,3),Y(:,4))); s.Mmax = max(s.M); s.amax = max(s.acc)/9.80665;
s.delay = s.tapo - mot.tb; s.drift_apo = Y(end,1); s.Vapo = hypot(Y(end,3),Y(end,4)); s.qmax = max(s.q);
s.TW = mot.I/mot.tb/(s.m0*9.80665); i = mot.t>0; s.TWpk = max(mot.F(i))/(s.m0*9.80665);
% descent at sea-level-ish density, whole rocket (burnt-out case retained)
Sc = pi/4*((d.chute.D_in*0.0254)^2-(d.chute.spill_mm/1e3)^2);
s.Vd = sqrt(2*s.mb*9.80665/(1.2*Sc*d.chute.Cd)); 
% chute held shut by the Chute Release down to release_m; until then the separated halves tumble (tumble_CdA is an estimate: 0.56 x body side area + 1.42 x half the fin area)
s.Vt = sqrt(2*s.mb*9.80665/(1.2*d.chute.tumble_CdA_m2)); hr = min(d.chute.release_m, s.apogee);
s.tdesc = (s.apogee-hr)/s.Vt + hr/s.Vd; s.drift = wind*s.tdesc; s.drift_open = wind*s.apogee/s.Vd;

    function m = mass(t)
        b = interp1(mot.t,mot.cumI,min(t,mot.tb)); m = md+mot.m0-mot.mp*b;
    end
    function [dy,e] = rhs(t,y)
        m = mass(t); F = 0; if t < mot.tb, F = interp1(mot.t,mot.F,t); end
        h = d.site.elev_m+y(2); Tk = d.site.T_C+273.15-0.0065*y(2); P = 101325*(1-2.25577e-5*h)^5.25588;
        rho = P/287.05/Tk; c = sqrt(1.4*287.05*Tk); mu = 1.458e-6*Tk^1.5/(Tk+110.4);
        u = [cos(y(5)); sin(y(5))]; nrm = [-sin(y(5)); cos(y(5))];
        vr = [y(3)-wind; y(4)]; if ~off, vr = [y(3);y(4)]; end
        V = norm(vr); M = V/c; Q = rho*V^2/2; g = 9.80665*[0;-1];
        al = 0; if V > 0.5, al = atan2(-vr'*nrm, vr'*u); end
        CD = a.CD(M,V,rho,mu,t<mot.tb);
        xg = cg(m-md); N = Q*a.A*a.CN*sin(al)*min(1,cos(al));
        Fv = F*u - Q*a.A*CD*vr/max(V,1e-6) + N*nrm + m*g;
        if ~off
            ax = max(Fv'*u,0)*(t<mot.tb | y(4)>0); dy = [y(3);y(4);ax*u/m;0;0];
        else
            Iy = Id + md*((xd-xg)/1e3)^2 + (m-md)*(((xm-xg)/1e3)^2 + mot.L^2/12);
            mom = -N*(a.Xcp-xg)/1e3;                      % CP aft of CG turns the nose into the relative wind
            damp = -rho*V/2*a.A*sum(a.CNa.*((a.X-xg)/1e3).^2)*y(6);
            jet = -(F/ (mot.I/mot.mp))*((a.L-xg)/1e3)^2*y(6);
            dy = [y(3);y(4);Fv/m;y(6);(mom+damp+jet)/Iy];
        end
        e = [V,M,norm(dy(3:4)),al,Q];
    end
end
