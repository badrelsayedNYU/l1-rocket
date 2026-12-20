function mt = masses(d)
% Dry mass table from the SolidWorks part masses and the assembly placement, plus allowances for what is not modelled.
R = fullfile(fileparts(mfilename('fullpath')),'..','out');
p = readtable(fullfile(R,'part_mass.csv'),'ReadVariableNames',false,'Delimiter',',');
q = readmatrix(fullfile(R,'place.csv'),'OutputType','string','Delimiter',',');
S = jsondecode(fileread(fullfile(R,'stations.json')));
names = string(p.Var1); item = strings(0,1); m = []; x = []; len = [];
for i = 1:size(q,1)
    n = string(regexprep(char(q(i,1)),'^.*[\\/]|\.[A-Za-z]+$','')); if startsWith(n,"Motor_AeroTech"), continue, end   % place.csv holds Windows paths, which fileparts splits only on Windows
    k = find(names==n,1,'last'); T = double(q(i,2:13));              % x y z then the part axes as rows
    y = T(2) + [p.Var5(k) p.Var6(k) p.Var7(k)]*[T(5);T(8);T(11)];
    item(end+1,1) = n; m(end+1,1) = p.Var4(k); x(end+1,1) = S.LT-y; len(end+1,1) = partlen(n,d); %#ok<AGROW>
end
add = {"Epoxy (allowance)",35,980,200; "Primer and paint (allowance)",35,600,1100; "Screws, inserts, rivets, wire (allowance)",15,700,600};
item = [item; string(add(:,1))]; m = [m; cell2mat(add(:,2))]; x = [x; cell2mat(add(:,3))]; len = [len; cell2mat(add(:,4))];
mt = table(item,m,x,len,'VariableNames',{'item','mass_g','x_mm','len_mm'});
end
function L = partlen(n,d)
L = 20;
if n.startsWith("Nose"), L = 230; elseif n.startsWith("Payload"), L = d.payload_L; elseif n.startsWith("Booster"), L = d.booster_L;
elseif n.startsWith("Fin_Can"), L = 200; elseif n.startsWith("Motor_Tube"), L = d.mmt.L; elseif contains(n,["Rod","Coupler"]), L = 150;
elseif contains(n,["Sled","Parachute"]), L = 110; end
end
