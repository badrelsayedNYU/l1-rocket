% Wind limit of the Monte Carlo study with the Fluent centre of pressure in place of the one from aero.m (in progress).
% Writes ../results/mc_cp_cases.csv. The flights are those of run_monte_carlo.m up to the end of the rail (seed 1), on the 1.83 m and 2.44 m rails.
% Fluent ran 4 to 18 deg, so a flight that leaves the rail at a larger angle of attack is counted as unsafe: nothing is known there.
% Set mcN before running to change the number of flights (default 1000).
cd(fileparts(mfilename('fullpath'))); t0 = tic; if ~exist('mcN','var'), mcN = 1000; end
d = jsondecode(fileread('../design.json')); D = d.D; A = aero(d); xcg_fluent = 801.4;      % mm, the CG that fluent/aoa_margin.py takes its margins about
c = cp_table('../fluent/aoa_table.csv','medium','k-omega SST'); a = c.alpha_deg;
% the same Fluent fins with published crossflow data on the nose and tube: the margins of fluent/aoa_margin.csv, turned back into a CP
q = regexp(strtrim(fileread('../fluent/aoa_margin.csv')),'\r?\n','split'); h = strsplit(q{1},','); xj = nan(size(a));
for i = 2:numel(q)
    v = strsplit(q{i},',','CollapseDelimiters',false); g = @(n) v{strcmp(h,n)};
    if strcmp(g('mesh'),'medium') && strcmp(g('turbulence_model'),'k-omega SST') && str2double(g('roll_deg')) == 0
        xj(a == str2double(g('alpha_deg'))) = xcg_fluent + D*str2double(g('margin_crossflow_data_cal'));
    end
end
assert(~any(isnan(xj)), 'run_cp_cases: aoa_margin.csv has no crossflow margin at one of the angles of aoa_table.csv')
names = {'Fluent k-omega SST','Fluent fins with crossflow data on the body'}; X = [c.Xcp_mm xj];
winds = (0:0.25:14)'; nw = numel(winds);
f = fopen('../results/mc_cp_cases.csv','w'); fprintf(f,'cp,rail_m,safe_wind_m_s\n');
for L = [1.83 2.44]
    R = monte_carlo(struct('N',mcN,'stop','rail','rail',L,'winds',winds)); p = R.p; al = zeros(mcN,nw);
    for j = 1:nw                                                        % angle of attack leaving the rail at each pad wind, as in monte_carlo.m
        w = winds(j); W = [w*(min(max(R.h_rail,p.zref),p.ztop)/p.zref).^p.shear + w*p.sig.gust*R.Z(:,12), w*p.sig.gust*R.Z(:,13), zeros(mcN,1)];
        vr = R.vrail.*R.u0 - W; al(:,j) = atan2(sqrt(sum(cross(R.u0,vr,2).^2,2)), sum(R.u0.*vr,2));
    end
    m0 = (arrayfun(A.Xcp_alpha,al) - R.xcg_rail)/D; assert(max(abs(mean(m0 >= p.margin_min)' - R.limit(:,2))) < 1e-12)   % the same angles as monte_carlo.m
    fprintf(f,'aero.m,%g,%.6g\n',L,R.safe_wind); ad = al*180/pi;
    for k = 1:size(X,2)
        m = (interp1(a, X(:,k), min(max(ad,a(1)),a(end))) - R.xcg_rail)/D; m(ad > a(end)) = -Inf;      % held below the first angle, unsafe above the last
        sh = mean(m >= p.margin_min)'; j = find(sh < 0.95,1);
        if isempty(j), sw = winds(end); elseif j == 1, sw = NaN; else, sw = winds(j-1) + (winds(j)-winds(j-1))*(sh(j-1)-0.95)/(sh(j-1)-sh(j)); end
        fprintf(f,'%s,%g,%.6g\n',names{k},L,sw);
    end
    fprintf('rail %g m done after %.0f s\n',L,toc(t0));
end
fclose(f);
