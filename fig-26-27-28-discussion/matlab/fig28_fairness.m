if ~exist("outDir","var")
    outDir = fullfile(fileparts(mfilename("fullpath")), "figures");
end
if ~isfolder(outDir)
    mkdir(outDir);
end

labs = ["Coexisting BSSs, EMLSR", "Coexisting BSSs, STR", ...
        "MLO and legacy, EMLSR", "MLO and legacy, STR"];
plotLabs = ["BSS EMLSR", "BSS STR", "Leg. EMLSR", "Leg. STR"];
vM = [0.9995 0.7952 0.1610 0.1632];
vN = [0.9933 0.9017 0.0993 0.1457];

cM = [0.267 0.005 0.329];
cN = [0.127 0.566 0.551];

fig = figure("Visible","off","Units","inches","Position",[1 1 3.15 2.05]);
ax = axes(fig); hold(ax,"on");
h = bar(ax, 1:4, [vM; vN].', "grouped", "EdgeColor","k", "LineWidth",0.6);
h(1).FaceColor = cM; h(2).FaceColor = cN;
set(ax,"XTick",1:4,"XTickLabel",plotLabs,"FontSize",8,"XTickLabelRotation",0);
ylabel(ax,"Jain's Fairness Index","FontSize",9);
xlim(ax,[0.4 4.6]); ylim(ax,[0 1.08]);
legend(ax, ["MATLAB","ns-3"], "Location","northoutside","FontSize",7.5, "Orientation","horizontal");
grid(ax,"on"); set(ax,"GridLineStyle","--","GridColor",[0.8 0.8 0.8],"GridAlpha",0.8,"XGrid","off","Box","on","Layer","bottom");
set(fig,"PaperUnits","inches","PaperPosition",[0 0 3.15 2.05],"PaperSize",[3.15 2.05]);
print(fig, fullfile(outDir,"fairness.pdf"), "-dpdf", "-vector");
exportgraphics(fig, fullfile(outDir,"fairness_preview.png"), "Resolution",150);
close(fig);
for j = 1:4
    fprintf("%-26s MATLAB %.4f   ns-3 %.4f\n", labs(j), vM(j), vN(j));
end
