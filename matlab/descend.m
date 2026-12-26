function [xy,t] = descend(d, mb, apogee, xy0, W)
% Landing point of the two-stage descent that fly.m uses: the halves tumble from apogee to the Chute Release height, then the
% parachute carries the rocket down. Here the rocket drifts with the wind at each height. W is [wx wy] in m/s or rows of [height_m wx wy].
% mb is the burnout mass in kg, apogee in m above the pad, xy0 the point under apogee in m. Returns the landing point (m) and the descent time (s).
% Assumptions, as in fly.m: sea-level-ish density of 1.2 kg/m3, terminal speed from the start, no sideways speed carried over from the ascent.
g0 = 9.80665; Sc = pi/4*((d.chute.D_in*0.0254)^2-(d.chute.spill_mm/1e3)^2);
Vd = sqrt(2*mb*g0/(1.2*Sc*d.chute.Cd)); Vt = sqrt(2*mb*g0/(1.2*d.chute.tumble_CdA_m2)); hr = min(d.chute.release_m, apogee);
if size(W,1) == 1, W = [0 W(end-1:end); 1 W(end-1:end)]; end
w = @(h) interp1(W(:,1),W(:,2:3),min(max(h,W(1,1)),W(end,1)));
h1 = linspace(0,hr,max(ceil(hr),2))'; h2 = linspace(hr,apogee,max(ceil(apogee-hr),2))';
xy = xy0(:)' + trapz(h1,w(h1))/Vd + trapz(h2,w(h2))/Vt; t = hr/Vd + (apogee-hr)/Vt;
end
