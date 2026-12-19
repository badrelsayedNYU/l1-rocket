function Vf = flutter(d, G, h)
% NACA TN 4197 (Martin, 1958) fin flutter speed, m/s, at altitude h (m above sea level). G in Pa.
f = d.fin; S = (f.root+f.tip)/2*f.span; AR = f.span^2/S; lam = f.tip/f.root; tc = f.t/f.root;
P = 101325*(1-2.25577e-5*h)^5.25588; a = sqrt(1.4*287.05*(288.15-0.0065*h));
Vf = a*sqrt(G/(1.337*AR^3*P*(lam+1)/(2*(AR+2)*tc^3)));
end
