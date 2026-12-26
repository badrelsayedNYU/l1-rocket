function csvout(file, names, M)
% Writes a numeric table as CSV with 6 significant digits and LF line ends, the same on every machine. names is a cell array of column names.
f = fopen(file,'w'); fprintf(f,'%s\n',strjoin(names,','));
fprintf(f,[strjoin(repmat({'%.6g'},1,size(M,2)),',') '\n'],M'); fclose(f);
end
