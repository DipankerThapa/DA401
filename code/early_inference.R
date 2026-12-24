# Reproduce from the project root: Rscript code/early_inference.R
# Outputs are written to data/early_inference.
library(MASS)
library(jsonlite)
options(warn = 1, contrasts = c("contr.treatment", "contr.poly"), digits = 12)

# Data and model specification
output_dir <- "data/early_inference"
for (output_subdir in c(
  output_dir,
  file.path(output_dir, c("tables", "models", "figures"))
)) {
  dir.create(output_subdir, recursive = TRUE, showWarnings = FALSE)
}
categories <- c("breakfast_cereals", "yogurts", "bars", "packaged_snacks")
labels <- c("Breakfast cereals", "Yogurts", "Bars", "Packaged snacks")
limitation <- "Fixed 24 Sep 2026 snapshot; exported Nutri-Score version unresolved; cues are recorded OFF tags, not validated package presence/absence."
write_table <- function(x, name) {
  write.csv(
    x,
    file.path(output_dir, "tables", paste0(name, ".csv")),
    row.names = FALSE,
    na = ""
  )
}
primary_data <- read.csv(
  gzfile("data/processed/primary_analysis_provisional.csv.gz"),
  colClasses = "character",
  check.names = FALSE
)
feasibility_data <- read.csv(
  gzfile("data/harmonization/recomputation_feasibility_products.csv.gz"),
  colClasses = "character",
  check.names = FALSE
)
stopifnot(nrow(primary_data) == 17275, !anyDuplicated(primary_data$code))
prepare <- function(analysis_data, grade) {
  analysis_data$grade <- ordered(toupper(grade), levels = LETTERS[1:5])
  analysis_data$category <- factor(analysis_data$category, levels = categories)
  analysis_data$organic <- as.integer(analysis_data$organic_cue)
  analysis_data$no_added_sugar <- as.integer(analysis_data$no_added_sugar_cue)
  stopifnot(
    !anyNA(analysis_data[, c("grade", "category", "organic", "no_added_sugar")]),
    all(analysis_data$organic %in% 0:1),
    all(analysis_data$no_added_sugar %in% 0:1)
  )
  analysis_data
}
form <- grade ~ organic + no_added_sugar + category + organic:category + no_added_sugar:category

# Fitting helpers and joint Wald tests
capture_fit <- function(expr) {
  fit_warnings <- character()
  obj <- withCallingHandlers(expr, warning = function(w) {
    fit_warnings <<- c(fit_warnings, conditionMessage(w))
    invokeRestart("muffleWarning")
  })
  list(fit = obj, warnings = fit_warnings)
}
wald <- function(b, V, L) {
  e <- drop(L %*% b)
  S <- L %*% V %*% t(L)
  df <- qr(S)$rank
  v <- drop(t(e) %*% solve(S, e))
  data.frame(statistic = v, df = df, p_value = pchisq(v, df, lower.tail = FALSE))
}

# Expected-information score test of 33 added threshold-specific slopes.
# Full cumulative logits: logit P(Y<=k)=alpha_k-X beta_k.
# Null nuisance: 4 thresholds +11 common slopes. Deviations for k=2,3,4.
# Likelihood is multinomial over the five mutually exclusive grades; observations
# are not treated as four independent binary observations.

# Proportional-odds score diagnostics
po_score <- function(fit, analysis_data, X, tag) {
  b <- coef(fit)
  z <- fit$zeta
  K <- 4
  P <- ncol(X)
  Q <- K * (P + 1)
  U <- numeric(Q)
  I <- matrix(0, Q, Q)
  pat <- unique(analysis_data[, c("category", "organic", "no_added_sugar")])
  for (i in seq_len(nrow(pat))) {
    ix <- which(analysis_data$category == pat$category[i] & analysis_data$organic == pat$organic[i] & analysis_data$no_added_sugar == pat$no_added_sugar[i])
    x <- X[ix[1], ]
    F <- plogis(z - sum(x * b))
    logistic_density <- F * (1 - F)
    pr <- diff(c(0, F, 1))
    counts <- tabulate(as.integer(analysis_data$grade[ix]), 5)
    for (j in 1:5) {
      probability_gradient <- numeric(Q)
      if (j <= 4) probability_gradient[((j - 1) * (P + 1) + 1):(j * (P + 1))] <- logistic_density[j] * c(1, -x)
      if (j >= 2) probability_gradient[((j - 2) * (P + 1) + 1):((j - 1) * (P + 1))] <- -logistic_density[j - 1] * c(1, -x)
      U <- U + counts[j] * probability_gradient / pr[j]
      I <- I + length(ix) * tcrossprod(probability_gradient) / pr[j]
    }
  }
  A <- matrix(0, Q, 4 + P + 3 * P)
  for (k in 1:4) {
    A[(k - 1) * (P + 1) + 1, k] <- 1
    A[(k - 1) * (P + 1) + 1 + (1:P), 4 + (1:P)] <- diag(P)
  }
  for (k in 2:4) A[(k - 1) * (P + 1) + 1 + (1:P), 4 + P + (k - 2) * P + (1:P)] <- diag(P)
  ut <- drop(t(A) %*% U)
  it <- t(A) %*% I %*% A
  n <- 1:(4 + P)
  a <- (4 + P + 1):ncol(A)
  eff <- ut[a] - it[a, n] %*% solve(it[n, n], ut[n])
  J <- it[a, a] - it[a, n] %*% solve(it[n, n], it[n, a])
  st <- drop(t(eff) %*% solve(J, eff))
  res <- data.frame(
    test = "global proportional odds score",
    statistic = st,
    df = length(a),
    p_value = pchisq(st, length(a), lower.tail = FALSE)
  )
  for (j in 1:P) {
    term_indices <- j + c(0, P, 2 * P)
    v <- drop(t(eff[term_indices]) %*% solve(J[term_indices, term_indices], eff[term_indices]))
    res <- rbind(
      res,
      data.frame(
        test = paste("term", colnames(X)[j]),
        statistic = v,
        df = 3,
        p_value = pchisq(v, 3, lower.tail = FALSE)
      )
    )
  }
  res$log10_p_value <- pchisq(res$statistic, res$df, lower.tail = FALSE, log.p = TRUE) / log(10)
  write_table(res, paste0(tag, "_proportional_odds_score"))
  saveRDS(
    list(
      score = U,
      information = I,
      transformation = A,
      efficient_score = eff,
      efficient_information = J
    ),
    file.path(output_dir, "models", paste0(tag, "_po_score.rds"))
  )
  res
}

# Fit a cohort and calculate category-specific contrasts
fit_analysis <- function(analysis_data, tag) {
  cat("Fitting", tag, nrow(analysis_data), "products\n")
  flush.console()
  fit_result <- capture_fit(polr(
    form,
    analysis_data,
    method = "logistic",
    Hess = TRUE,
    control = list(maxit = 5000, reltol = 1e-12)
  ))
  model_fit <- fit_result$fit
  V <- vcov(model_fit)
  b <- coef(model_fit)
  X <- model.matrix(form, analysis_data)[, -1, drop = FALSE]
  P <- length(b)
  # Repeat from fitted values at tighter tolerance to check solution stability.
  refit_result <- capture_fit(polr(
    form,
    analysis_data,
    method = "logistic",
    Hess = TRUE,
    start = c(b + 0.1 * sin(seq_along(b)), model_fit$zeta + 0.1),
    control = list(maxit = 5000, reltol = 1e-13)
  ))
  eig <- eigen(model_fit$Hessian, symmetric = TRUE, only.values = TRUE)$values
  se <- sqrt(diag(V))[names(b)]
  coefficient_table <- data.frame(
    term = names(b),
    estimate = b,
    SE = se,
    OR = exp(b),
    CI_low = exp(b - 1.96 * se),
    CI_high = exp(b + 1.96 * se),
    z = b / se,
    p_value = 2 * pnorm(-abs(b / se)),
    row.names = NULL
  )
  write_table(coefficient_table, paste0(tag, "_coefficients"))
  write_table(
    data.frame(
      threshold = names(model_fit$zeta),
      estimate = model_fit$zeta,
      SE = sqrt(diag(V))[names(model_fit$zeta)]
    ),
    paste0(tag, "_thresholds")
  )
  write_table(data.frame(term = rownames(V), V, check.names = FALSE), paste0(tag, "_covariance"))
  cue_contrasts <- list()
  ii <- 0
  for (cue in c("organic", "no_added_sugar")) {
    for (cat in categories) {
      L <- setNames(rep(0, P), names(b))
      L[cue] <- 1
      if (cat != categories[1]) L[paste0(cue, ":category", cat)] <- 1
      e <- sum(L * b)
      s <- sqrt(drop(t(L) %*% V[names(b), names(b)] %*% L))
      ii <- ii + 1
      cue_contrasts[[ii]] <- data.frame(
        cue = cue,
        category = cat,
        log_OR = e,
        SE = s,
        OR = exp(e),
        CI_low = exp(e - 1.96 * s),
        CI_high = exp(e + 1.96 * s),
        z = e / s,
        p_value = 2 * pnorm(-abs(e / s))
      )
    }
  }
  cue_contrasts <- do.call(rbind, cue_contrasts)
  write_table(cue_contrasts, paste0(tag, "_category_cue_contrasts"))
  interaction_tests <- list()
  for (cue in c("organic", "no_added_sugar", "both")) {
    interaction_indices <- if (cue == "both") grep(":", names(b)) else grep(paste0("^", cue, ":"), names(b))
    L <- diag(P)[interaction_indices, , drop = FALSE]
    interaction_tests[[cue]] <- cbind(cue = cue, wald(b, V[names(b), names(b)], L))
  }
  interaction_tests <- do.call(rbind, interaction_tests)
  write_table(interaction_tests, paste0(tag, "_interaction_wald"))
  # Numerical derivative of the negative log likelihood on the natural threshold scale.
  nll <- function(theta) {
    eta <- drop(X %*% theta[1:P])
    cum <- sapply(theta[P + 1:4], function(z) plogis(z - eta))
    pr <- cbind(cum, 1) - cbind(0, cum)
    -sum(log(pr[cbind(seq_len(nrow(analysis_data)), as.integer(analysis_data$grade))]))
  }
  theta <- c(b, model_fit$zeta)
  grad <- sapply(seq_along(theta), function(j) {
    up <- dn <- theta
    up[j] <- up[j] + 1e-5
    dn[j] <- dn[j] - 1e-5
    (nll(up) - nll(dn)) / 2e-5
  })
  # Verify predicted cumulative odds ratios at all four cutoffs for each contrast.
  signrows <- list()
  j <- 0
  for (i in seq_len(nrow(cue_contrasts))) {
    comparison_data <- analysis_data[rep(1, 2), , drop = FALSE]
    comparison_data$category <- factor(rep(cue_contrasts$category[i], 2), levels = categories)
    comparison_data$organic <- 0L
    comparison_data$no_added_sugar <- 0L
    comparison_data[[cue_contrasts$cue[i]]] <- 0:1
    pr <- predict(model_fit, comparison_data, type = "probs")
    cumulative_probabilities <- t(apply(pr, 1, cumsum))[, 1:4]
    odds <- (1 - cumulative_probabilities) / cumulative_probabilities
    odds_ratios <- odds[2, ] / odds[1, ]
    stopifnot(max(abs(log(odds_ratios) - cue_contrasts$log_OR[i])) < 1e-8)
    j <- j + 1
    signrows[[j]] <- data.frame(
      cue = cue_contrasts$cue[i],
      category = cue_contrasts$category[i],
      cutoff = LETTERS[1:4],
      predicted_worse_odds_ratio = odds_ratios,
      exp_contrast = cue_contrasts$OR[i]
    )
  }
  write_table(do.call(rbind, signrows), paste0(tag, "_sign_verification"))
  sparse <- list()
  j <- 0
  for (cat in categories) {
    for (cue in c("organic", "no_added_sugar")) {
      for (k in 1:4) {
        category_data <- analysis_data[analysis_data$category == cat, ]
        tab <- table(factor(category_data[[cue]], levels = 0:1), factor(as.integer(category_data$grade) > k, levels = c(FALSE, TRUE)))
        j <- j + 1
        sparse[[j]] <- data.frame(
          category = cat,
          cue = cue,
          cutoff = paste0(LETTERS[k], " | ", LETTERS[k + 1]),
          untagged_better = tab[1, 1],
          untagged_worse = tab[1, 2],
          tagged_better = tab[2, 1],
          tagged_worse = tab[2, 2],
          min_cell = min(tab),
          zero_cell = any(tab == 0),
          cell_under_5 = any(tab < 5)
        )
      }
    }
  }
  sparse <- do.call(rbind, sparse)
  write_table(sparse, paste0(tag, "_cumulative_sparse_cells"))
  joint <- as.data.frame(table(
    analysis_data$category,
    analysis_data$organic,
    analysis_data$no_added_sugar,
    analysis_data$grade
  ))
  names(joint) <- c("category", "organic", "no_added_sugar", "grade", "n")
  write_table(joint, paste0(tag, "_joint_grade_cells"))
  # Binary cutoff models are diagnostic only, same covariates. Flag unstable estimates.
  binary <- list()
  binary_models <- list()
  binary_warnings <- character()
  for (k in 1:4) {
    analysis_data$worse <- as.integer(analysis_data$grade) > k
    gg <- capture_fit(glm(
      update(form, worse ~ .),
      data = analysis_data,
      family = binomial(),
      control = glm.control(maxit = 200, epsilon = 1e-10)
    ))
    cutoff_model <- gg$fit
    binary_models[[k]] <- cutoff_model
    if (length(gg$warnings)) binary_warnings <- c(binary_warnings, paste(LETTERS[k], gg$warnings))
    co <- coef(summary(cutoff_model))
    binary[[k]] <- data.frame(
      cutoff = LETTERS[k],
      term = rownames(co),
      estimate = co[, 1],
      SE = co[, 2],
      OR = exp(co[, 1]),
      converged = cutoff_model$converged,
      unstable = abs(co[, 1]) > 10 | co[, 2] > 5,
      row.names = NULL
    )
  }
  write_table(do.call(rbind, binary), paste0(tag, "_cutoff_logit_diagnostics"))
  saveRDS(binary_models, file.path(output_dir, "models", paste0(tag, "_cutoff_models.rds")))
  po <- po_score(model_fit, analysis_data, X, tag)
  info <- list(
    analysis = tag,
    N = nrow(analysis_data),
    outcome = if (tag == "primary") "original exported grade; algorithm unresolved" else "conditional 2023 arithmetic; not fully verified or harmonized",
    method = "MASS::polr logistic; optim BFGS",
    convergence = model_fit$convergence,
    optimizer_evaluations = model_fit$niter,
    controls = list(maxit = 5000, reltol = 1e-12),
    logLik = as.numeric(logLik(model_fit)),
    AIC = AIC(model_fit),
    parameter_count = length(theta),
    design_rank = qr(X)$rank,
    hessian_min_eigenvalue = min(eig),
    hessian_condition = max(eig) / min(eig),
    max_abs_numerical_gradient = max(abs(grad)),
    gradient_per_product = max(abs(grad)) / nrow(analysis_data),
    refit_convergence = refit_result$fit$convergence,
    refit_max_parameter_change = max(abs(c(coef(refit_result$fit), refit_result$fit$zeta) - theta)),
    refit_logLik_change = as.numeric(logLik(refit_result$fit) - logLik(model_fit)),
    max_abs_slope = max(abs(b)),
    max_slope_SE = max(se),
    flag_abs_beta_over_10 = any(abs(b) > 10),
    flag_SE_over_5 = any(se > 5),
    min_fitted_grade_probability = min(model_fit$fitted.values),
    max_fitted_grade_probability = max(model_fit$fitted.values),
    warnings = unique(c(fit_result$warnings, refit_result$warnings)),
    binary_warnings = binary_warnings,
    sparse_marginal_cutoffs_under_5 = sum(sparse$cell_under_5),
    sparse_marginal_cutoffs_zero = sum(sparse$zero_cell),
    joint_grade_zero_cells = sum(joint$n == 0),
    limitation = limitation
  )
  write_json(
    info,
    file.path(output_dir, paste0(tag, "_fit_diagnostics.json")),
    pretty = TRUE,
    auto_unbox = TRUE,
    digits = 15
  )
  saveRDS(model_fit, file.path(output_dir, "models", paste0(tag, "_polr.rds")))
  saveRDS(refit_result$fit, file.path(output_dir, "models", paste0(tag, "_polr_refit.rds")))
  stopifnot(
    model_fit$convergence == 0,
    refit_result$fit$convergence == 0,
    all(is.finite(V)),
    min(eig) > 0,
    info$refit_max_parameter_change < .01,
    info$gradient_per_product < 1e-5
  )
  list(
    fit = model_fit,
    contrasts = cue_contrasts,
    po = po,
    info = info,
    interactions = interaction_tests,
    data = analysis_data
  )
}

# Primary analysis and conditional sensitivity comparison
primary <- fit_analysis(prepare(primary_data, primary_data$nutriscore_grade), "primary")
matched_indices <- match(primary_data$code, feasibility_data$code)
conditional_grades <- feasibility_data$conditional_recomputed_grade_2023[matched_indices]
sensitivity_eligible <- !is.na(conditional_grades) & conditional_grades != ""
stopifnot(sum(sensitivity_eligible) == 11379)
sensitivity <- fit_analysis(
  prepare(primary_data[sensitivity_eligible, ], conditional_grades[sensitivity_eligible]),
  "conditional_2023"
)
sensitivity_comparison <- merge(
  primary$contrasts,
  sensitivity$contrasts,
  by = c("cue", "category"),
  suffixes = c("_primary", "_conditional_2023")
)
sensitivity_comparison$same_direction <- sign(sensitivity_comparison$log_OR_primary) == sign(sensitivity_comparison$log_OR_conditional_2023)
write_table(sensitivity_comparison, "sensitivity_direction_magnitude")
write_table(
  data.frame(
    category = categories,
    primary_N = as.integer(table(primary$data$category)),
    conditional_N = as.integer(table(sensitivity$data$category))
  ),
  "sensitivity_category_counts"
)
capture.output(sessionInfo(), file = file.path(output_dir, "sessionInfo.txt"))
saveRDS(
  list(
    primary = primary$info,
    sensitivity = sensitivity$info,
    formula = form,
    category_levels = categories,
    outcome_levels = LETTERS[1:5]
  ),
  file.path(output_dir, "models", "analysis_specification.rds")
)
cat("Both fits complete\n")
print(primary$contrasts)
print(primary$po[1, ])
print(sensitivity$contrasts)

# Figures: vector PDF and high-resolution PNG.

# Figures and captions
palette <- c("#087F5B", "#86B84C", "#F2CC4D", "#EF9250", "#C84443")
draw_grade_distributions <- function() {
  par(
    mfrow = c(2, 4),
    mar = c(4, 3.3, 3.0, .7),
    oma = c(5, 0, 5, 0),
    family = "sans",
    las = 1,
    cex = .95
  )
  for (cue in c("organic", "no_added_sugar")) {
    for (cat in categories) {
      category_data <- primary$data[primary$data$category == cat, ]
      ta <- table(category_data$grade, factor(category_data[[cue]], levels = 0:1))
      pp <- prop.table(ta, 2) * 100
      bp <- barplot(
        pp,
        col = palette,
        border = NA,
        ylim = c(0, 100),
        axes = FALSE,
        names.arg = c("Untagged", "Tagged"),
        space = .35,
        cex.names = .95
      )
      axis(
        2,
        at = seq(0, 100, 25),
        labels = paste0(seq(0, 100, 25), "%"),
        cex.axis = .8,
        tck = -.02
      )
      box(bty = "l", col = "#BCC4C9")
      for (j in 1:2) {
        mid <- cumsum(pp[, j]) - pp[, j] / 2
        for (k in 1:5) {
          if (pp[k, j] >= 7) {
            text(
              bp[j],
              mid[k],
              sprintf("%.0f%%", pp[k, j]),
              cex = .85,
              col = if (k %in% c(1, 5)) "white" else "#172C3D"
            )
          }
        }
      }
      title(main = labels[match(cat, categories)], cex.main = 1.1, col.main = "#172C3D", line = .6)
      mtext(paste0("n = ", format(colSums(ta), big.mark = ",")), 1, at = bp, line = 2, cex = .78)
      if (cat == categories[1]) {
        mtext(
          if (cue == "organic") "ORGANIC TAG" else "NO-ADDED-SUGAR TAG",
          3,
          line = 2.3,
          adj = 0,
          cex = .85,
          font = 2,
          col = "#226174"
        )
      }
    }
  }
  mtext(
    "Recorded cues and Nutri-Score distributions",
    outer = TRUE,
    side = 3,
    line = 2.7,
    cex = 1.6,
    font = 2,
    col = "#172C3D"
  )
  mtext(
    "Full provisional France cohort · 17,275 products · within-group percentages",
    outer = TRUE,
    side = 3,
    line = 1.2,
    cex = .95
  )
  par(fig = c(0, 1, 0, 1), new = TRUE, mar = rep(0, 4), oma = rep(0, 4))
  plot.new()
  legend(
    "bottom",
    inset = .078,
    legend = c("A · most favorable", "B", "C", "D", "E · least favorable"),
    fill = palette,
    border = NA,
    horiz = TRUE,
    bty = "n",
    cex = .9
  )
  text(
    .5,
    .04,
    "Original exported grades; algorithm version unresolved. Untagged means not recorded, not verified cue absence.",
    cex = .79,
    col = "#425A69"
  )
  text(
    .5,
    .017,
    "Fixed 24 September 2026 snapshot. Panels show marginal cue groups; the same products appear in both rows.",
    cex = .79,
    col = "#425A69"
  )
}
draw_common_odds_ratios <- function() {
  cue_contrasts <- primary$contrasts
  cols <- rep(c("#176B87", "#AD4C2F"), each = 4)
  yy <- c(9, 8, 7, 6, 4, 3, 2, 1)
  par(mar = c(7, 12, 5, 10), family = "sans", las = 1, xpd = NA)
  plot(
    1,
    1,
    type = "n",
    log = "x",
    xlim = c(.05, 4),
    ylim = c(.4, 10),
    axes = FALSE,
    xlab = "",
    ylab = ""
  )
  abline(v = c(.05, .1, .25, .5, 1, 2, 4), col = "#E1E6EA", lwd = .7, xpd = FALSE)
  abline(v = 1, col = "#566775", lty = 2, lwd = 1.5, xpd = FALSE)
  segments(cue_contrasts$CI_low, yy, cue_contrasts$CI_high, yy, col = cols, lwd = 2.4)
  points(cue_contrasts$OR, yy, pch = rep(c(16, 18), each = 4), col = cols, cex = 1.3)
  axis(
    1,
    at = c(.05, .1, .25, .5, 1, 2, 4),
    labels = c("0.05", "0.10", "0.25", "0.5", "1", "2", "4"),
    cex.axis = .95
  )
  axis(2, at = yy, labels = rep(labels, 2), tick = FALSE, cex.axis = 1)
  text(.05, 9.65, "ORGANIC TAG", adj = 0, font = 2, col = cols[1])
  text(.05, 4.65, "NO-ADDED-SUGAR TAG", adj = 0, font = 2, col = cols[5])
  text(4.35, 9.65, "OR (95% CI)", adj = 0, font = 2, cex = .95)
  text(
    4.35,
    yy,
    sprintf("%.2f (%.2f-%.2f)", cue_contrasts$OR, cue_contrasts$CI_low, cue_contrasts$CI_high),
    adj = 0,
    cex = .93
  )
  title(
    main = "Preliminary cue associations vary by food category",
    cex.main = 1.35,
    col.main = "#172C3D",
    line = 3
  )
  mtext(
    "Tagged versus untagged · adjusted for the other recorded cue · N = 17,275",
    3,
    line = 1.5,
    cex = .95
  )
  mtext("Odds ratio for a less favorable Nutri-Score (log scale)", 1, line = 2.4, cex = 1)
  mtext(
    "OR < 1: more favorable association                         OR > 1: less favorable association",
    1,
    line = 3.8,
    cex = .8
  )
  mtext(
    "Original exported grades; algorithm version unresolved. Recorded tags are not image-validated cues.",
    1,
    line = 4.9,
    cex = .76
  )
  mtext(
    "95% model-based Wald CIs; exploratory, unadjusted for multiplicity. Proportional-odds diagnostics indicate lack of fit.",
    1,
    line = 5.8,
    cex = .76
  )
}
for (fig in 1:2) {
  fun <- if (fig == 1) draw_grade_distributions else draw_common_odds_ratios
  w <- if (fig == 1) 13.5 else 11.5
  ht <- if (fig == 1) 9 else 8.5
  name <- file.path(output_dir, "figures", paste0("figure_", fig))
  pdf(paste0(name, ".pdf"), width = w, height = ht, useDingbats = FALSE)
  fun()
  dev.off()
  # Use an available PNG device; statistical estimates are unchanged.
  png(paste0(name, ".png"), width = w, height = ht, units = "in", res = 300, type = if (capabilities("cairo")) "cairo" else if (capabilities("aqua")) "quartz" else getOption("bitmapType"))
  fun()
  dev.off()
}
writeLines(c(
  "Figure 1. Descriptive Nutri-Score distributions. Bars show A–E proportions within each category and recorded cue status. Each product appears once per cue panel; cue panels overlap. Sample sizes are printed below bars. A is most favorable and E least favorable.",
  "Figure 2. Preliminary proportional-odds associations. Category-specific odds ratios compare tagged with untagged products, conditional on the other recorded cue. The model includes category indicators and interactions of each cue with category, with cereals and untagged as references. OR>1 indicates greater cumulative odds of a less favorable grade. Bars are model-based 95% Wald confidence intervals. The proportional-odds assumption is not supported; these common ORs are preliminary summaries rather than reliable cutoff-invariant effects.", limitation
), file.path(output_dir, "FIGURE_CAPTIONS.txt"))
