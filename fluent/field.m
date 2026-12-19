% Cell-centre Mach number near the nose from a saved Fluent case -> field_<case>.csv (x, y, Mach)
here = fileparts(mfilename('fullpath'));
for c = ["vk_1.2" "vk_0.5"]
    f = char(fullfile(here, c+".cas.h5")); g = strrep(f,'.cas.','.dat.');
    P = h5read(f,'/meshes/1/nodes/coords/1')'; n = double(h5read(f,'/meshes/1/faces/nodes/1/nodes')); n = reshape(n,2,[])';
    c0 = double(h5read(f,'/meshes/1/faces/c0/1')); c1 = double(h5read(f,'/meshes/1/faces/c1/1')); c1(end+1:numel(c0)) = 0;
    e = (P(n(:,1),1:2)+P(n(:,2),1:2))/2; k = c1 > 0; id = [c0; c1(k)]; e = [e; e(k,:)];
    q = @(s) h5read(g, char("/results/1/phase-1/cells/"+s+"/1")); N = numel(q("SV_T"));
    cnt = accumarray(id,1,[N 1]); assert(all(cnt==4)); x = accumarray(id,e(:,1),[N 1])/4; y = accumarray(id,e(:,2),[N 1])/4;
    M = hypot(q("SV_U"),q("SV_V"))./sqrt(1.4*287.05*q("SV_T")); w = x>-.25 & x<.55;
    writematrix([x(w) y(w) M(w)], fullfile(here,'..','results',"mach_"+c+".csv"));
    far = abs(x+2)<.5 & y>1; fprintf('%s: %d cells, far upstream Mach %.4f, max %.3f\n', c, N, mean(M(far)), max(M))
end
