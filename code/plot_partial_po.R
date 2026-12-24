
# Read saved cutoff estimates; no model fitting
output_dir <- "data/partial_po"
cutoff_results <- read.csv(file.path(output_dir, "tables", "cutoff_cue_associations.csv"))
categories <- c("breakfast_cereals", "yogurts", "bars", "packaged_snacks")
category_labels <- c("Breakfast cereals", "Yogurts", "Bars", "Packaged snacks")

# Draw one panel per cue and food category
draw_cutoff_associations <- function() {
  par(
    mfrow = c(2, 4),
    mar = c(3.7, 4.9, 3.3, .7),
    oma = c(6, 0, 4.2, 0),
    family = "sans",
    las = 1,
    cex = 1
  )
  for (cue in c("organic", "no_added_sugar")) {
    for (cat in categories) {
      category_results <- cutoff_results[cutoff_results$cue == cue & cutoff_results$category == cat, ]
      cue_color <- if (cue == "organic") "#176B87" else "#AD4C2F"
      plot(
        1,
        1,
        type = "n",
        log = "x",
        xlim = c(.02, 5),
        ylim = c(.5, 4.5),
        axes = FALSE,
        xlab = "",
        ylab = ""
      )
      abline(v = c(.03, .1, .3, 1, 3), col = "#E1E6EA", lwd = .7)
      abline(v = 1, col = "#566775", lty = 2, lwd = 1.3)
      cutoff_positions <- 4:1
      estimable <- !is.na(category_results$OR)
      segments(
        category_results$CI_low[estimable],
        cutoff_positions[estimable],
        category_results$CI_high[estimable],
        cutoff_positions[estimable],
        col = cue_color,
        lwd = 2
      )
      points(
        category_results$OR[estimable],
        cutoff_positions[estimable],
        pch = if (cue == "organic") 16 else 18,
        col = cue_color,
        cex = 1.15
      )
      if (any(!estimable)) {
        text(
          .23,
          cutoff_positions[!estimable],
          "Not estimable",
          col = "#64727B",
          cex = .8
        )
      }
      axis(
        1,
        at = c(.03, .1, .3, 1, 3),
        labels = c("0.03", "0.1", "0.3", "1", "3"),
        cex.axis = .82,
        tck = -.02
      )
      axis(
        2,
        at = cutoff_positions,
        labels = c("A | B-E", "A-B | C-E", "A-C | D-E", "A-D | E"),
        tick = FALSE,
        cex.axis = .85
      )
      title(
        main = category_labels[match(cat, categories)],
        line = .7,
        cex.main = 1.12,
        col.main = "#172C3D"
      )
      if (cat == categories[1]) {
        mtext(
          if (cue == "organic") "ORGANIC TAG" else "NO-ADDED-SUGAR TAG",
          3,
          line = 2.5,
          adj = 0,
          font = 2,
          cex = .82,
          col = cue_color
        )
      }
      mtext("Odds ratio (log scale)", 1, line = 2.2, cex = .8)
    }
  }
  mtext(
    "Cue associations depend on the Nutri-Score cutoff",
    3,
    outer = TRUE,
    line = 1.8,
    font = 2,
    cex = 1.5,
    col = "#172C3D"
  )
  mtext(
    "Generalized ordered-logit diagnostic | Full provisional France cohort, N = 17,275",
    3,
    outer = TRUE,
    line = .7,
    cex = .95
  )
  par(fig = c(0, 1, 0, 1), new = TRUE, mar = rep(0, 4), oma = rep(0, 4), cex = 1)
  plot.new()
  plot.window(xlim = c(0, 1), ylim = c(0, 1), xaxs = "i", yaxs = "i")
  notes <- c(
    "Tagged versus untagged, adjusting for the other recorded cue. OR > 1: greater odds of the less favorable, right-hand grade group.",
    "Points and bars: diagnostic ORs and approximate 95% identifiable-block Wald intervals. No finite full-model MLE; yogurt endpoints separate.",
    "Original exported Nutri-Score; algorithm version unresolved. Fixed 24 September 2026 snapshot. No grade collapsing.",
    "Recorded OFF tags are not image-validated package claims; untagged does not establish absence. Not estimable results are intentionally omitted."
  )
  for (i in 1:4) text(.5, .082 - (i - 1) * .020, notes[i], cex = .78, col = "#425A69")
}

# Save the PDF and PNG figures
pdf(
  file.path(output_dir, "figures", "cutoff_associations.pdf"),
  width = 14,
  height = 9,
  useDingbats = FALSE
)
draw_cutoff_associations()
dev.off()
png(
  file.path(output_dir, "figures", "cutoff_associations.png"),
  width = 14,
  height = 9,
  units = "in",
  res = 300,
  type = if (capabilities("cairo")) "cairo" else if (capabilities("aqua")) "quartz" else getOption("bitmapType")
)
draw_cutoff_associations()
dev.off()
