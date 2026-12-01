if ~exist("outDir","var")
    outDir = fullfile(fileparts(mfilename("fullpath")), "figures");
end
if ~isfolder(outDir)
    mkdir(outDir);
end

mSlo4a = 4.572; mStr2 = 5.598;
mSlo4b = 4.572; mEm2  = 13.620; mStr11 = 1.972;
nSlo4a = 1.042; nStr2 = 1.672;
nSlo4b = 1.042; nEm2  = 1.660; nStr11 = 0.388;

g = @(m,s) 100*(m - s)/s;

labs = ["MLO-STR:2", "MLO-EMLSR:2", "MLO-STR:1+1"];
vM = [g(mStr2,mSlo4a), g(mEm2,mSlo4b), g(mStr11,mSlo4b)];
vN = [g(nStr2,nSlo4a), g(nEm2,nSlo4b), g(nStr11,nSlo4b)];

cM = [0.267 0.005 0.329];
cN = [0.127 0.566 0.551];

fig = figure("Visible","off","Units","inches","Position",[1 1 3.15 2.05]);
ax = axes(fig); hold(ax,"on");
h = bar(ax, 1:3, [vM; vN].', "grouped", "EdgeColor","k", "LineWidth",0.6);
h(1).FaceColor = cM; h(2).FaceColor = cN;
allv = [vM vN];
span = max(allv) - min(min(allv),0);
set(ax,"XTick",1:3,"XTickLabel",labs,"FontSize",8,"XTickLabelRotation",0);
xlabel(ax,"MLO configuration","FontSize",9);
ylabel(ax,"Median latency change [%]","FontSize",9);
xlim(ax,[0.4 3.6]);
ylim(ax,[min(min(allv),0) - 0.12*span, max(allv) + 0.12*span]);
yline(ax, 0, "k-", "LineWidth",0.8);
legend(ax, ["MATLAB","ns-3"], "Location","northoutside","FontSize",7.5, "Orientation","horizontal");
grid(ax,"on"); set(ax,"GridLineStyle","--","GridColor",[0.8 0.8 0.8],"GridAlpha",0.8,"XGrid","off","Box","on","Layer","bottom");
set(fig,"PaperUnits","inches","PaperPosition",[0 0 3.15 2.05],"PaperSize",[3.15 2.05]);
print(fig, fullfile(outDir,"latencyIncrease_contention.pdf"), "-dpdf", "-vector");
exportgraphics(fig, fullfile(outDir,"latChange_preview.png"), "Resolution",150);
close(fig);
for j = 1:3
    fprintf("%-14s MATLAB %+7.1f%%   ns-3 %+7.1f%%\n", labs(j), vM(j), vN(j));
end
