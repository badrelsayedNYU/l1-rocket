% Fin and hardware trade behind revision 3: the revision 2 fin, the chosen fin and the cases between them, flown on the H100W.
% Fin can mass for each case is the current CAD mass plus an analytic difference in fin volume, so only the row that matches
% design.json is a CAD number. stab_wind4 is the margin leaving the rail in a 4 m/s crosswind with body lift.
cd(fileparts(mfilename('fullpath'))); d0 = jsondecode(fileread('../design.json')); mt0 = masses(d0); mo = motor_read("H100W");
G = 2.3e9/(2*1.35); r = d0.D/2; x0 = d0.nose.L+d0.payload_L+d0.band_L+d0.booster_L;
%        span root tip sweep t   rods(1 = aluminium)  root leading edge aft of the can front
C = [76 160 62 104 4.0 0 15
     76 160 62 104 4.0 1 15
     84 150 60 100 4.0 1 15
     90 150 60 100 4.0 1 15
     90 150 60 100 4.5 1 15
     96 150 60 100 4.5 1 15
     90 150 60 100 4.5 1 22
     90 150 50 104 4.5 1 22
     92 150 55 100 4.5 1 22
     90 150 60 100 4.25 1 22
     96 150 60 100 4.5 1 22
     90 150 60 100 4.5 0 22];
T = table();
for i = 1:size(C,1)
    d = d0; d.fin.span = C(i,1); d.fin.root = C(i,2); d.fin.tip = C(i,3); d.fin.sweep = C(i,4); d.fin.t = C(i,5); d.fin.x_from_can_fwd = C(i,7); mt = mt0;
    [v0,c0] = finvol(d0,r,x0); [v1,c1] = finvol(d,r,x0); k = mt.item=="Fin_Can_F370";
    m1 = mt.mass_g(k)+d0.abs_g_cc*(v1-v0); mt.x_mm(k) = (mt.mass_g(k)*mt.x_mm(k)+d0.abs_g_cc*(v1*c1-v0*c0))/m1; mt.mass_g(k) = m1;
    rod = [25.305 8.704]; mt.mass_g(mt.item=="AvBay_Rod_10-24") = rod(C(i,6)+1);                 % 3.2236 cm3 each in steel or aluminium
    s = fly(d,mt,mo,0); a = s.a; al = atan(4/s.vrail); Vf = flutter(d,G,d.site.elev_m+300);
    T = [T; table(C(i,1),C(i,2),C(i,3),C(i,4),C(i,5),C(i,7),C(i,6),s.m0*1e3,m1,a.Xcp,s.xcg0,s.stab0,s.stabb,(a.Xcp_alpha(al)-(a.Xcp-s.stabrail*d.D))/d.D,s.vrail,s.Vmax,s.apogee,s.delay,s.Vd,Vf,Vf/s.Vmax, ...
        'VariableNames',{'span','root','tip','sweep','t','x_fwd','al_rods','liftoff_g','fincan_g','CP','CG','stab0','stabb','stab_wind4','vrail','Vmax','apogee','delay','Vd','Vf_tn4197','margin'})]; %#ok<AGROW>
end
disp(T); writetable(T,'../results/trade_rev3.csv');

function [v,c] = finvol(d,r,x0)
% volume (cm3) and centroid station (mm from the nose tip) of the three fins with their through-wall webs
f = d.fin; xf = x0+f.x_from_can_fwd; p = polyshape([xf xf+f.sweep xf+f.sweep+f.tip xf+f.root xf+f.root xf],[r r+f.span r+f.span r 21.2 21.2]);
[c,~] = centroid(p); v = 3*area(p)*f.t/1e3;
end
