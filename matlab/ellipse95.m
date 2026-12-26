function e = ellipse95(x, y)
% 95% ellipse of a cloud of points, from its mean and covariance (exact for a normal cloud). x and y are columns in m.
% e.cx, e.cy centre; e.a, e.b half axes; e.angle_deg direction of the long axis from x, in (-90, 90]; e.inside share of the points inside.
k = -2*log(0.05);                                                     % 95% point of chi-squared with 2 degrees of freedom
C = cov([x y]); [V,L] = eig(C); [l,i] = sort(diag(L),'descend'); v = V(:,i(1));
e.cx = mean(x); e.cy = mean(y); e.a = sqrt(k*l(1)); e.b = sqrt(k*l(2));
ang = atan2d(v(2),v(1)); e.angle_deg = ang - 180*(ang > 90) + 180*(ang <= -90);
q = [x-e.cx y-e.cy]; e.inside = mean(sum((q/C).*q,2) <= k);
end
