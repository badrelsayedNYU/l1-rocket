function c = cp_table(file, mesh, model, roll)
% Centre of pressure against angle of attack from a CFD table, to use in place of the Barrowman and body lift value of aero.m. In progress.
% c = cp_table(file, mesh, model, roll)
%   file   CSV with a header row and at least the columns alpha_deg, roll_deg, mesh, turbulence_model and Xcp_mm (mm aft of the nose tip).
%          Lines that start with # are skipped. Where the file also has N_N and M_nose_Nm (normal force, and moment about the nose tip with
%          x aft, so that Xcp = -M/N), every Xcp_mm is checked against them to 0.5 mm.
%   mesh, model   the rows to use, as written in the mesh and turbulence_model columns
%   roll   roll position to use, deg (default 0, the wind between two fins)
% c.alpha_deg, c.Xcp_mm   the table rows used, sorted by angle; rows with no Xcp (0 deg, where the normal force is zero) are left out
% c.Xcp(al)   CP in mm from the nose tip at angle of attack al in rad: linear between the rows, and held at the first and last row outside them.
%             With a single row it is that row's value at every angle, which is only good for checking a file that is still filling up.
% c.all       every row of the file: alpha_deg, roll_deg, Xcp_mm as columns and mesh, model as cell arrays, for the spread between meshes and rolls
if nargin < 4, roll = 0; end
f = fopen(file,'r'); assert(f > 0, 'cp_table: cannot open %s', file); L = {};
while true, s = fgetl(f); if ~ischar(s), break, end, s = strtrim(s); s(s == 65279) = []; if ~isempty(s) && s(1) ~= '#', L{end+1} = s; end, end, fclose(f);  %#ok<AGROW>
unq = @(q) regexprep(strtrim(q),'^"|"$','');
h = unq(strsplit(L{1},',')); col = @(n) find(strcmp(h,n),1);
need = {'alpha_deg','roll_deg','mesh','turbulence_model','Xcp_mm'}; for i = 1:numel(need), assert(~isempty(col(need{i})), 'cp_table: no column %s', need{i}); end
n = numel(L)-1; al = nan(n,1); ro = nan(n,1); x = nan(n,1); me = cell(n,1); mo = cell(n,1); chk = ~isempty(col('N_N')) && ~isempty(col('M_nose_Nm'));
for i = 1:n
    q = unq(strsplit(L{i+1},',','CollapseDelimiters',false)); assert(numel(q) == numel(h), 'cp_table: row %d has %d fields, the header has %d', i, numel(q), numel(h));
    al(i) = str2double(q{col('alpha_deg')}); ro(i) = str2double(q{col('roll_deg')}); x(i) = str2double(q{col('Xcp_mm')}); me{i} = q{col('mesh')}; mo{i} = q{col('turbulence_model')};
    if chk && ~isnan(x(i)), xm = -1e3*str2double(q{col('M_nose_Nm')})/str2double(q{col('N_N')}); assert(abs(xm-x(i)) < 0.5, 'cp_table: row %d has Xcp_mm %g but -M/N gives %g mm', i, x(i), xm); end
end
c.all = struct('alpha_deg',al,'roll_deg',ro,'Xcp_mm',x,'mesh',{me},'model',{mo});
k = strcmp(me,mesh) & strcmp(mo,model) & ro == roll & ~isnan(x) & al > 0;
assert(any(k), 'cp_table: no row with a CP for mesh %s, model %s, roll %g', mesh, model, roll);
[a,j] = sort(al(k)); xk = x(k); xk = xk(j); assert(all(diff(a) > 0), 'cp_table: two rows at the same angle');
c.alpha_deg = a; c.Xcp_mm = xk;
if numel(a) == 1, c.Xcp = @(v) xk + 0*v; else, c.Xcp = @(v) interp1(a, xk, min(max(abs(v)*180/pi, a(1)), a(end))); end
end
