function a = aero(d)
% Barrowman CNa and CP (subsonic) plus a component drag build-up after the OpenRocket method.
D = d.D; r = D/2; f = d.fin; A = pi*r^2;
x0 = d.nose.L + d.payload_L + d.band_L + d.booster_L;     % fin can front face
xf = x0 + f.x_from_can_fwd;                               % fin root leading edge
a.L = x0 + d.fincan.L; a.A = A/1e6; a.D = D/1e3;
% nose: CNa = 2, CP = L - Vol/Abase = L/2 for a von Karman (C = 0) shape
CN1 = 2; X1 = 0.5*d.nose.L;
Lf = hypot(f.sweep + f.tip/2 - f.root/2, f.span);          % mid-chord line length
K = 1 + r/(f.span + r);
CN2 = K*4*f.n*(f.span/D)^2/(1 + sqrt(1 + (2*Lf/(f.root+f.tip))^2));
X2 = xf + f.sweep/3*(f.root+2*f.tip)/(f.root+f.tip) + (f.root+f.tip-f.root*f.tip/(f.root+f.tip))/6;
a.CNa = [CN1 CN2]; a.X = [X1 X2]; a.CN = CN1+CN2; a.Xcp = (CN1*X1+CN2*X2)/a.CN;
% wetted areas
Sn = integral(@(x) 2*pi*vk(x,d).*sqrt(1+dvk(x,d).^2), 1e-3*d.nose.L, d.nose.L);
a.Sb = (Sn + pi*D*(a.L-d.nose.L))/1e6;
a.Sf = 2*f.n*(f.root+f.tip)/2*f.span/1e6;
a.mac = 2/3*(f.root+f.tip-f.root*f.tip/(f.root+f.tip));
% body lift at angle of attack (Galejs, as used by OpenRocket): CN = 1.1*Aplan/Aref*sin(alpha)^2 at the planform centroid
Apn = integral(@(x) 2*vk(x,d), 0, d.nose.L); Xpn = integral(@(x) 2*vk(x,d).*x, 0, d.nose.L); Lc = a.L-d.nose.L;
a.Ap = Apn + D*Lc; a.Xp = (Xpn + D*Lc*(d.nose.L+Lc/2))/a.Ap;
a.Xcp_alpha = @(al) (a.CN*a.Xcp + 1.1*a.Ap/A*sin(al)*a.Xp)/(a.CN + 1.1*a.Ap/A*sin(al));   % CP at angle of attack al (rad)
a.CD = @(M,V,rho,mu,Fon) cd_total(M,V,rho,mu,Fon,a,d);
end

function y = vk(x,d)
t = acos(1-2*x/d.nose.L); y = d.D/2*sqrt(max(t-sin(2*t)/2,0)/pi);
end
function y = dvk(x,d)
h = 1e-4*d.nose.L; y = (vk(min(x+h,d.nose.L),d)-vk(x-h,d))./(min(x+h,d.nose.L)-x+h);
end

function [c,p] = cd_total(M,V,rho,mu,Fon,a,d)
V = max(V,1); L = a.L/1e3; Rs = d.finish_um*1e-6; f = d.fin;
Re = rho*V*L/mu;
Cf = max(1/(1.5*log(max(Re,1e4))-5.6)^2, 0.032*(Rs/L)^0.2)*(1-0.1*M^2);
fb = a.L/d.D;
p.friction_body = Cf*(1+1/(2*fb))*a.Sb/a.A;
p.friction_fins = Cf*(1+2*f.t/a.mac)*a.Sf/a.A;
cb = 0.12+0.13*M^2;                                       % base pressure drag
An = pi/4*0.0381^2*Fon;                                   % motor face does not see base drag while it burns
p.base = cb*(a.A-An)/a.A;
fr = f.n*f.t*f.span/1e6/a.A;                              % fin frontal area ratio
sw = atan(f.sweep/f.span);
p.fin_edges = fr*(((1-M^2)^-0.417-1)*cos(sw)^2 + cb/2);    % rounded leading edge, rounded trailing edge
p.rail_buttons = 2*1.0*(11e-3*9e-3)/a.A*0.85;              % two 1010 buttons, stagnation-type drag
q = struct2array_(p); c = sum(q);
end
function v = struct2array_(s), v = cellfun(@(n) s.(n), fieldnames(s)); end
