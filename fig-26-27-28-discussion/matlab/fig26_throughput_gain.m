if ~exist("outDir","var")
    outDir = fullfile(fileparts(mfilename("fullpath")), "figures");
end
if ~isfolder(outDir)
    mkdir(outDir);
end

mSloBase = 927;      mStrBase = 1854;
mSloE1   = 666.8383; mStrE1   = 2000.6800; mEmE1 = 664.2909;
mSloDL   = 603.0947; mStrDL   = 1180.9957; mEmDL = 714.6219;
mSloUL   = 596.9039; mStrUL   = 1191.0200; mEmUL = 838.3453;

nSloBase = 1116.311; nStrBase = 2230.293;
nStrE1   = 176.63;   nEmE1    = -2.56;
nSloDL   = 211.306;  nStrDL   = 335.282;   nEmDL = 407.744;
nSloUL   = 247.962;  nStrUL   = 419.842;   nEmUL = 264.081;

g = @(m,s) 100*(m - s)./s;

labs = ["Baseline", "Scen. #1", "OBSS DL", "OBSS UL"];
strM = [g(mStrBase,mSloBase), g(mStrE1,mSloE1), g(mStrDL,mSloDL), g(mStrUL,mSloUL)];
strN = [g(nStrBase,nSloBase), nStrE1,           g(nStrDL,nSloDL), g(nStrUL,nSloUL)];

emLabs = ["Scen. #1", "OBSS DL", "OBSS UL"];
emM = [g(mEmE1,mSloE1), g(mEmDL,mSloDL), g(mEmUL,mSloUL)];
emN = [nEmE1,           g(nEmDL,nSloDL), g(nEmUL,nSloUL)];

cM = [0.267 0.005 0.329];
cN = [0.127 0.566 0.551];

panels = {labs, strM, strN, "thrGain"; emLabs, emM, emN, "thrGainEMLSR"};

for p = 1:2
    L = panels{p,1}; vM = panels{p,2}; vN = panels{p,3}; name = panels{p,4};
    k = numel(L);
    fig = figure("Visible","off","Units","inches","Position",[1 1 3.15 2.05]);
    ax = axes(fig); hold(ax,"on");
    h = bar(ax, 1:k, [vM; vN].', "grouped", "EdgeColor","k", "LineWidth",0.6);
    h(1).FaceColor = cM; h(2).FaceColor = cN;
    allv = [vM vN];
    span = max(allv) - min(min(allv),0);
    set(ax,"XTick",1:k,"XTickLabel",L,"FontSize",8,"XTickLabelRotation",0);
    xlabel(ax,"Scenario","FontSize",9);
    ylabel(ax,"Throughput gain [%]","FontSize",9);
    xlim(ax,[0.4 k+0.6]);
    ylim(ax,[min(min(allv),0) - 0.12*span, max(allv) + 0.20*span]);
    yline(ax, 0, "k-", "LineWidth",0.8);
    legend(ax, ["MATLAB","ns-3"], "Location","northoutside","FontSize",7.5, "Orientation","horizontal");
    grid(ax,"on"); set(ax,"GridLineStyle","--","GridColor",[0.8 0.8 0.8],"GridAlpha",0.8,"XGrid","off","Box","on","Layer","bottom");
    set(fig,"PaperUnits","inches","PaperPosition",[0 0 3.15 2.05],"PaperSize",[3.15 2.05]);
    print(fig, fullfile(outDir, name + ".pdf"), "-dpdf", "-vector");
    exportgraphics(fig, fullfile(outDir, name + "_preview.png"), "Resolution",150);
    close(fig);
    fprintf("%s:\n", name);
    for j = 1:k
        fprintf("  %-16s MATLAB %+7.1f%%   ns-3 %+7.1f%%\n", L(j), vM(j), vN(j));
    end
end
