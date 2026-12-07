library(xcms)

args = commandArgs(trailingOnly = TRUE)

path = args[1]
outputName = args[2]
print(path)
matchesPath = paste(path, "/matches.csv", sep="")
print(matchesPath)

matches = read.csv(matchesPath)
intensities = matches[,14:length(matches)]
intensities = t(intensities)
load(paste(path, "/xcms_set.RData", sep=""))

peak_plots<- getEIC(xset_final, groupidx= matches$ft.index)

# for(i in 1:nrow(matches)) {
#     jpeg(paste(path, "/", as.character(i), "_", matches[i, "target.name"],"_eic.jpg", sep= ""))
#     plot(peak_plots, groupidx = i)
#     dev.off()
#     jpeg(paste(path, "/", as.character(i), "_", matches[i, "target.name"],"_intensities.jpg", sep= ""))
#     barplot(intensities[,i], main="Intensity by sample")
#     dev.off()
# }		

num_rep = length(xset_final@filepaths)
color_palette = c("#fd5901", "#f78104", "#faab36", "#299000", "#6edb44", "#568301", "#462292", "#001a83", "#481791")
color_palette = color_palette[1:num_rep]

pdf(file = outputName)
for(i in 1:nrow(matches)) {
    plot(peak_plots, groupidx = i, col = color_palette, legtext = matches[i, "target.name"])
}

dev.off()