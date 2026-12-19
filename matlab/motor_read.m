function m = motor_read(name)
% RASP .eng file -> thrust curve and masses (kg, m, N, s)
f = readlines(fullfile(fileparts(mfilename('fullpath')),'..','motors',"AeroTech_"+name+".eng"));
f = strtrim(f); f = f(f ~= "" & ~startsWith(f,";"));
h = split(f(1)); m.name = h(1); m.d = str2double(h(2))/1e3; m.L = str2double(h(3))/1e3;
m.mp = str2double(h(5)); m.m0 = str2double(h(6));
c = str2double(split(f(2:end))); m.t = [0; c(:,1)]; m.F = [0; c(:,2)];
m.I = trapz(m.t,m.F); m.tb = m.t(end);
m.cumI = cumtrapz(m.t,m.F)/m.I;     % propellant burned in proportion to impulse
end
