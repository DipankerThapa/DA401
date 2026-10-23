# Exploratory partial and generalized ordered-logit models.
# Run from project root: Rscript code/partial_po.R
# Base-R constrOptim enforces noncrossing logits on all 16 observed covariate patterns.
library(MASS)
library(jsonlite)
options(warn = 1, digits = 12)

# Data and grouped grade counts
output_dir <- "data/partial_po"
for (d in c("tables", "models", "figures")) dir.create(file.path(output_dir, d), recursive = TRUE, showWarnings = FALSE)
write_tab <- function(x, n) {
  write.csv(
    x,
    file.path(output_dir, "tables", paste0(n, ".csv")),
    row.names = FALSE,
    na = ""
  )
}
analysis_data <- read.csv(
  gzfile("data/processed/primary_analysis_provisional.csv.gz"),
  colClasses = "character"
)
categories <- c("breakfast_cereals", "yogurts", "bars", "packaged_snacks")
category_labels <- c("Breakfast cereals", "Yogurts", "Bars", "Packaged snacks")
analysis_data$category <- factor(analysis_data$category, levels = categories)
analysis_data$organic <- as.integer(analysis_data$organic_cue)
analysis_data$no_added_sugar <- as.integer(analysis_data$no_added_sugar_cue)
analysis_data$grade <- ordered(toupper(analysis_data$nutriscore_grade), levels = LETTERS[1:5])
stopifnot(nrow(analysis_data) == 17275, !anyNA(analysis_data$grade))
form <- ~ organic + no_added_sugar + category + organic:category + no_added_sugar:category
patterns <- expand.grid(organic = 0:1, no_added_sugar = 0:1, category = categories)
patterns$category <- factor(patterns$category, levels = categories)
X <- model.matrix(form, patterns)
coefficient_names <- colnames(X)
J <- ncol(X)
C <- t(sapply(
  1:16,
  function(i) {
    tabulate(
      as.integer(analysis_data$grade[
        analysis_data$organic == patterns$organic[i] &
          analysis_data$no_added_sugar == patterns$no_added_sugar[i] &
          analysis_data$category == patterns$category[i]
      ]),
      5
    )
  }
))
stopifnot(sum(C) == 17275, J == 12)

# Select provisional common slopes using the earlier diagnostics
po <- readRDS("data/early_inference/models/primary_polr.rds")
saved_term_tests <- read.csv("data/early_inference/tables/primary_proportional_odds_score.csv")
terms <- saved_term_tests[-1, ]
terms$term <- sub("^term ", "", terms$test)
# Exploratory threshold .01 plus substantive cutoff evidence; not a confirmatory selection procedure.
proportional_terms <- c("no_added_sugar:categoryyogurts", "no_added_sugar:categorypackaged_snacks")
terms$decision <- ifelse(
  terms$term %in% proportional_terms,
  "retain proportional provisionally",
  "allow cutoff-specific slopes"
)
write_tab(terms, "term_selection")

# Map common and cutoff-specific parameters to the full coefficient matrix
build_parameter_map <- function(common) {
  B <- matrix(0, J * 4, 0)
  names <- character()
  init <- numeric()
  for (j in 1:J) {
    if (coefficient_names[j] %in% common) {
      v <- numeric(J * 4)
      v[j + J * (0:3)] <- 1
      B <- cbind(B, v)
      names <- c(names, coefficient_names[j])
      init <- c(init, coef(po)[coefficient_names[j]])
    } else {
      for (k in 1:4) {
        v <- numeric(J * 4)
        v[j + J * (k - 1)] <- 1
        B <- cbind(B, v)
        names <- c(names, paste0(coefficient_names[j], "@", LETTERS[k]))
        init <- c(init, if (j == 1) -po$zeta[k] else coef(po)[coefficient_names[j]])
      }
    }
  }
  colnames(B) <- names
  list(B = B, start = unname(init))
}

# Joint likelihood and analytic gradient
negative_log_likelihood <- function(t, B, deriv = FALSE) {
  coefficient_matrix <- matrix(B %*% t, J, 4)
  eta <- X %*% coefficient_matrix
  # P(grade > cutoff); adjacent differences give each individual grade probability.
  cumulative_probabilities <- plogis(eta)
  grade_probabilities <- cbind(1, cumulative_probabilities) - cbind(cumulative_probabilities, 0)
  if (!deriv) {
    if (any(grade_probabilities <= 0 & C > 0) || any(grade_probabilities < -1e-14)) {
      return(1e100)
    }
    return(-sum(C[C > 0] * log(grade_probabilities[C > 0])))
  }
  # Empty grade cells contribute no likelihood term, so avoid dividing by zero.
  ratio <- matrix(0, 16, 5)
  observed_cells <- C > 0
  ratio[observed_cells] <- C[observed_cells] / grade_probabilities[observed_cells]
  G <- matrix(0, J, 4)
  for (k in 1:4) {
    G[, k] <- crossprod(
      X,
      (ratio[, k] - ratio[, k + 1]) * cumulative_probabilities[, k] *
        (1 - cumulative_probabilities[, k])
    )
  }
  drop(crossprod(B, as.vector(G)))
}
checks <- list()

# Constrained fitting and numerical checks
fit_one <- function(tag, common) {
  cat("Fitting", tag, "\n")
  flush.console()
  parameter_map <- build_parameter_map(common)
  B <- parameter_map$B
  A <- matrix(0, 48, J * 4)
  # Adjacent cumulative logits must stay ordered for each observed cue/category pattern.
  for (k in 1:3) {
    A[((k - 1) * 16 + 1):(k * 16), ] <- cbind(
      matrix(0, 16, J * (k - 1)), X, -X, matrix(0, 16, J * (3 - k))
    )
  }
  ui <- A %*% B
  ci <- rep(1e-8, 48)
  fn <- function(t) negative_log_likelihood(t, B)
  gr <- function(t) negative_log_likelihood(t, B, TRUE)
  fit_warnings <- character()
  fit <- withCallingHandlers(constrOptim(
    parameter_map$start,
    fn,
    gr,
    ui = ui,
    ci = ci,
    method = "BFGS",
    mu = 1e-7,
    control = list(maxit = 6000, reltol = 1e-12),
    outer.iterations = 60,
    outer.eps = 1e-9
  ), warning = function(w) {
    fit_warnings <<- c(fit_warnings, conditionMessage(w))
    invokeRestart("muffleWarning")
  })
  H <- optimHess(fit$par, fn, gr)
  ee <- eigen(H, symmetric = TRUE)
  V <- tryCatch(solve(H), error = function(e) matrix(NA, ncol(B), ncol(B)))
  full <- matrix(B %*% fit$par, J, 4)
  eta <- X %*% full
  cumulative_probabilities <- plogis(eta)
  grade_probabilities <- cbind(1, cumulative_probabilities) - cbind(cumulative_probabilities, 0)
  # Refit with tighter tolerances to check for separation.
  refit <- withCallingHandlers(constrOptim(
    fit$par,
    fn,
    gr,
    ui = ui,
    ci = ci,
    method = "BFGS",
    mu = 1e-8,
    control = list(maxit = 6000, reltol = 1e-13),
    outer.iterations = 60,
    outer.eps = 1e-10
  ), warning = function(w) {
    fit_warnings <<- c(fit_warnings, conditionMessage(w))
    invokeRestart("muffleWarning")
  })
  ng <- sapply(seq_along(fit$par), function(j) {
    a <- b <- fit$par
    a[j] <- a[j] + 1e-5
    b[j] <- b[j] - 1e-5
    (fn(a) - fn(b)) / 2e-5
  })
  info <- list(
    model = tag,
    N = sum(C),
    parameter_count = ncol(B),
    common_terms = common,
    cutoff_specific_terms = setdiff(coefficient_names, common),
    method = "base R constrOptim / BFGS, analytic multinomial likelihood gradient",
    convergence = fit$convergence,
    message = fit$message,
    counts = fit$counts,
    outer_iterations = fit$outer.iterations,
    logLik = -fn(fit$par),
    refit_convergence = refit$convergence,
    refit_logLik = -fn(refit$par),
    refit_max_parameter_change = max(abs(refit$par - fit$par)),
    max_abs_gradient = max(abs(gr(fit$par))),
    analytic_numerical_gradient_difference = max(abs(ng - gr(fit$par))),
    min_hessian_eigenvalue = min(ee$values),
    max_hessian_eigenvalue = max(ee$values),
    hessian_condition = if (min(ee$values) > 0) max(ee$values) / min(ee$values) else NA,
    max_abs_parameter = max(abs(fit$par)),
    min_ordering_slack = min(ui %*% fit$par - ci),
    min_grade_probability = min(grade_probabilities),
    max_rowsum_error = max(abs(rowSums(grade_probabilities) - 1)),
    warnings = unique(fit_warnings),
    finite_unpenalized_MLE = FALSE,
    reason = "No grade E yogurts: cutoff-specific yogurt E intercept can diverge; numerical stopping does not establish a finite MLE.",
    limitation = "Exported grades, version unresolved; recorded tags, not image-validated presence/absence."
  )
  write_json(
    info,
    file.path(output_dir, paste0(tag, "_diagnostics.json")),
    pretty = TRUE,
    auto_unbox = TRUE,
    digits = 15
  )
  write_tab(
    data.frame(
      parameter = colnames(B),
      estimate = fit$par,
      SE = if (all(is.finite(V))) sqrt(pmax(0, diag(V))) else NA
    ),
    paste0(tag, "parameters")
  )
  write_tab(cbind(patterns, grade_probabilities), paste0(tag, "grade_probabilities"))
  obj <- list(
    fit = fit,
    refit = refit,
    B = B,
    H = H,
    V = V,
    full = full,
    X = X,
    C = C,
    patterns = patterns,
    info = info,
    ui = ui,
    ci = ci
  )
  saveRDS(obj, file.path(output_dir, "models", paste0(tag, ".rds")))
  print(info[c(
    "convergence",
    "logLik",
    "refit_max_parameter_change",
    "min_hessian_eigenvalue",
    "max_abs_parameter"
  )])
  obj
}
# Verify exact likelihood/gradient against the existing proportional-odds model first.

# Compare with the original model, then fit the exploratory alternatives
parameter_map <- build_parameter_map(coefficient_names[-1])
stopifnot(abs(negative_log_likelihood(parameter_map$start, parameter_map$B) + as.numeric(logLik(po))) < 1e-6)
partial_fit <- fit_one("partial_candidate", proportional_terms)
cat("No finite partial-model estimate for the yogurt E cutoff; fitting the generalized diagnostic.\n")
generalized_fit <- fit_one("generalized_diagnostic", character())
# Diagnostic contrast uncertainty from identifiable category blocks. Remove only
# the divergent E-yogurt nuisance block from information inversion, NOT outcomes/rows.
# Report no OR/CI for nonidentified yogurt E or separated yogurt no-added-sugar C.
# Category-specific parameterization: eta_k = a_category,k + b_org,category,k*org + b_nas,category,k*nas.

# Category-specific contrasts and separated yogurt outcomes
W <- matrix(0, 48, 48)
contrast_names <- character()
ii <- 0
for (k in 1:4) {
  for (cat in categories) {
    for (v in c("intercept", "organic", "no_added_sugar")) {
      ii <- ii + 1
      contrast_names[ii] <- paste(cat, v, LETTERS[k], sep = "|")

      # Transformation from original full coefficients to this category-specific contrast.
      if (v == "intercept") {
        W[ii, 1 + J * (k - 1)] <- 1
        if (cat != categories[1]) {
          W[
            ii,
            match(paste0("category", cat), coefficient_names) + J * (k - 1)
          ] <- 1
        }
      } else {
        W[ii, match(v, coefficient_names) + J * (k - 1)] <- 1
        if (cat != categories[1]) {
          W[
            ii,
            match(paste0(v, ":category", cat), coefficient_names) + J * (k - 1)
          ] <- 1
        }
      }
    }
  }
}
Fmap <- W %*% generalized_fit$B
Winv <- solve(Fmap)
theta <- drop(Fmap %*% generalized_fit$fit$par)
Hb <- t(Winv) %*% generalized_fit$H %*% Winv
nonestimable_indices <- grep("yogurts.*\\|D$", contrast_names)
nonestimable_indices <- c(nonestimable_indices, which(contrast_names == "yogurts|no_added_sugar|C"))
estimable_indices <- setdiff(1:48, nonestimable_indices)
Vb <- matrix(NA, 48, 48)
Vb[estimable_indices, estimable_indices] <- solve(Hb[estimable_indices, estimable_indices])
stopifnot(min(eigen(
  Hb[estimable_indices, estimable_indices],
  symmetric = TRUE,
  only.values = TRUE
)$values) > 0)
# Verify the identifiable estimates/intervals as separated probabilities tend to zero.
# These are numerical approximations to the boundary limit, not penalties or a new
# finite-MLE claim. All original five-grade likelihood cells and all products remain.

# Check estimable contrasts as separated probabilities approach zero
limits <- list()
limit_checks <- list()
for (tail in c(25, 35)) {
  fixed <- theta
  fixed[grep("yogurts.*\\|D$", contrast_names)] <- 0
  fixed[which(contrast_names == "yogurts|intercept|D")] <- -2 * tail
  fixed[which(contrast_names == "yogurts|no_added_sugar|C")] <- -tail
  decode <- function(v) {
    th <- fixed
    th[estimable_indices] <- v
    drop(Winv %*% th)
  }
  ff <- function(v) negative_log_likelihood(decode(v), generalized_fit$B)
  gg <- function(v) drop(t(Winv[, estimable_indices, drop = FALSE]) %*% negative_log_likelihood(decode(v), generalized_fit$B, TRUE))
  cf <- fixed
  cf[estimable_indices] <- 0
  u <- generalized_fit$ui %*% Winv[, estimable_indices, drop = FALSE]
  ci <- generalized_fit$ci - drop(generalized_fit$ui %*% Winv %*% cf)
  rr <- constrOptim(
    fixed[estimable_indices],
    ff,
    gg,
    ui = u,
    ci = ci,
    method = "BFGS",
    mu = 1e-8,
    control = list(maxit = 6000, reltol = 1e-13),
    outer.iterations = 60,
    outer.eps = 1e-10
  )
  hh <- optimHess(rr$par, ff, gg)
  vv <- solve(hh)
  th <- fixed
  th[estimable_indices] <- rr$par
  limits[[as.character(tail)]] <- list(theta = th, V = vv, H = hh, fit = rr, logLik = -ff(rr$par))
  limit_checks[[as.character(tail)]] <- data.frame(
    tail_magnitude = tail,
    logLik = -ff(rr$par),
    convergence = rr$convergence,
    max_gradient = max(abs(gg(rr$par))),
    min_eigenvalue = min(eigen(hh, symmetric = TRUE, only.values = TRUE)$values)
  )
}
estimate_difference <- max(abs(limits[["25"]]$theta[estimable_indices] - limits[["35"]]$theta[estimable_indices]))
se_difference <- max(abs(sqrt(diag(limits[["25"]]$V)) - sqrt(diag(limits[["35"]]$V))))
stopifnot(estimate_difference < .001, se_difference < .001)
limit_check_table <- do.call(rbind, limit_checks)
limit_check_table$max_finite_estimate_difference <- estimate_difference
limit_check_table$max_finite_SE_difference <- se_difference
write_tab(limit_check_table, "boundary_limit_stability")
saveRDS(limits, file.path(output_dir, "models", "boundary_limit_checks.rds"))
theta <- limits[["35"]]$theta
Vb[estimable_indices, estimable_indices] <- limits[["35"]]$V
generalized_fit$full <- matrix(generalized_fit$B %*% Winv %*% theta, J, 4)

# Cutoff-specific odds ratios and uncertainty
rows <- list()
ii <- 0
for (cue in c("organic", "no_added_sugar")) {
  for (cat in categories) {
    for (k in 1:4) {
      ix <- match(paste(cat, cue, LETTERS[k], sep = "|"), contrast_names)
      e <- theta[ix]
      se <- sqrt(Vb[ix, ix])
      unstable <- ix %in% nonestimable_indices || !is.finite(se) || se > 5 || abs(e) > 10
      ii <- ii + 1
      rows[[ii]] <- data.frame(
        cue = cue,
        category = cat,
        cutoff = LETTERS[k],
        comparison = c("A versus B-E", "A-B versus C-E", "A-C versus D-E", "A-D versus E")[k],
        log_OR = if (unstable) NA else e,
        SE = if (unstable) NA else se,
        OR = if (unstable) NA else exp(e),
        CI_low = if (unstable) NA else exp(e - 1.96 * se),
        CI_high = if (unstable) NA else exp(e + 1.96 * se),
        status = if (unstable) "not finitely estimable: separation / no E yogurts" else "diagnostic identifiable-block Wald approximation",
        raw_log_OR = e
      )
    }
  }
}
cutoff_results <- do.call(rbind, rows)
write_tab(cutoff_results, "cutoff_cue_associations")
saveRDS(
  list(
    theta = theta,
    names = contrast_names,
    information = Hb,
    covariance = Vb,
    nonfinite_indices = nonestimable_indices
  ),
  file.path(output_dir, "models", "identifiable_block_inference.rds")
)
# Confirm parameterization directly from predicted cumulative odds.

# Check the odds-ratio direction against predicted cumulative odds
sign_error <- 0
for (i in 1:nrow(cutoff_results)) {
  r <- cutoff_results[i, ]
  if (is.na(r$OR)) next
  z <- patterns$category == r$category & patterns[[if (r$cue == "organic") "no_added_sugar" else "organic"]] == 0
  xx <- X[z, , drop = FALSE]
  od <- exp(xx %*% generalized_fit$full[, match(r$cutoff, LETTERS[1:4])])
  ord <- order(patterns[z, r$cue])
  sign_error <- max(sign_error, abs(log(od[ord[2]] / od[ord[1]]) - r$log_OR))
}
write_json(
  list(
    nested_PO_logLik_error = abs(negative_log_likelihood(parameter_map$start, parameter_map$B) + as.numeric(logLik(po))),
    sign_log_OR_max_error = sign_error,
    identifiable_information_min_eigenvalue = min(eigen(
      Hb[estimable_indices, estimable_indices],
      symmetric = TRUE,
      only.values = TRUE
    )$values),
    note = "Generalized diagnostic has boundary MLE; block covariance is a limiting local approximation, not regular full-model inference."
  ),
  file.path(output_dir, "verification.json"),
  pretty = TRUE,
  auto_unbox = TRUE
)
capture.output(sessionInfo(), file = file.path(output_dir, "sessionInfo.txt"))
cat("Finished diagnostic alternative; no regular finite full-model MLE claimed.\n")
