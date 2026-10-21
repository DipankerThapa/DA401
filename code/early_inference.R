# Reproduce from the project root: Rscript code/early_inference.R
# Outputs are written to data/early_inference.
library(MASS)
library(jsonlite)
options(warn=1, contrasts=c('contr.treatment','contr.poly'), digits=12)
out <- 'data/early_inference'
for (d in c(out, file.path(out,c('tables','models','figures')))) dir.create(d,recursive=TRUE,showWarnings=FALSE)
cats <- c('breakfast_cereals','yogurts','bars','packaged_snacks')
labels <- c('Breakfast cereals','Yogurts','Bars','Packaged snacks')
limitation <- 'Fixed 24 Sep 2026 snapshot; exported Nutri-Score version unresolved; cues are recorded OFF tags, not validated package presence/absence.'
write_table <- function(x,name) write.csv(x,file.path(out,'tables',paste0(name,'.csv')),row.names=FALSE,na='')
p <- read.csv(gzfile('data/processed/primary_analysis_provisional.csv.gz'),colClasses='character',check.names=FALSE)
h <- read.csv(gzfile('data/harmonization/recomputation_feasibility_products.csv.gz'),colClasses='character',check.names=FALSE)
stopifnot(nrow(p)==17275,!anyDuplicated(p$code))
prepare <- function(d,grade) {
 d$grade <- ordered(toupper(grade),levels=LETTERS[1:5]);d$category <- factor(d$category,levels=cats)
 d$organic <- as.integer(d$organic_cue);d$no_added_sugar <- as.integer(d$no_added_sugar_cue)
 stopifnot(!anyNA(d[,c('grade','category','organic','no_added_sugar')]),all(d$organic %in% 0:1),all(d$no_added_sugar %in% 0:1));d
}
form <- grade ~ organic + no_added_sugar + category + organic:category + no_added_sugar:category
capture_fit <- function(expr) { ww <- character(); obj <- withCallingHandlers(expr,warning=function(w){ww <<- c(ww,conditionMessage(w));invokeRestart('muffleWarning')});list(fit=obj,warnings=ww) }
wald <- function(b,V,L) {e <- drop(L%*%b);S <- L%*%V%*%t(L);df <- qr(S)$rank;v <- drop(t(e)%*%solve(S,e));data.frame(statistic=v,df=df,p_value=pchisq(v,df,lower.tail=FALSE))}

# Expected-information score test of 33 added threshold-specific slopes.
# Full cumulative logits: logit P(Y<=k)=alpha_k-X beta_k.
# Null nuisance: 4 thresholds +11 common slopes. Deviations for k=2,3,4.
# Likelihood is multinomial over the five mutually exclusive grades; observations
# are not treated as four independent binary observations.
po_score <- function(fit,d,X,tag) {
 b <- coef(fit);z <- fit$zeta;K <- 4;P <- ncol(X);Q <- K*(P+1)
 U <- numeric(Q);I <- matrix(0,Q,Q)
 pat <- unique(d[,c('category','organic','no_added_sugar')])
 for (i in seq_len(nrow(pat))) {
  ix <- which(d$category==pat$category[i]&d$organic==pat$organic[i]&d$no_added_sugar==pat$no_added_sugar[i])
  x <- X[ix[1],];F <- plogis(z-sum(x*b));f <- F*(1-F);pr <- diff(c(0,F,1));counts <- tabulate(as.integer(d$grade[ix]),5)
  for (j in 1:5) {
   g <- numeric(Q)
   if(j<=4) g[((j-1)*(P+1)+1):(j*(P+1))] <- f[j]*c(1,-x)
   if(j>=2) g[((j-2)*(P+1)+1):((j-1)*(P+1))] <- -f[j-1]*c(1,-x)
   U <- U+counts[j]*g/pr[j];I <- I+length(ix)*tcrossprod(g)/pr[j]
  }
 }
 A <- matrix(0,Q,4+P+3*P)
 for(k in 1:4) {A[(k-1)*(P+1)+1,k]<-1;A[(k-1)*(P+1)+1+(1:P),4+(1:P)]<-diag(P)}
 for(k in 2:4) A[(k-1)*(P+1)+1+(1:P),4+P+(k-2)*P+(1:P)]<-diag(P)
 ut <- drop(t(A)%*%U);it <- t(A)%*%I%*%A;n <- 1:(4+P);a <- (4+P+1):ncol(A)
 eff <- ut[a]-it[a,n]%*%solve(it[n,n],ut[n]);J <- it[a,a]-it[a,n]%*%solve(it[n,n],it[n,a])
 st <- drop(t(eff)%*%solve(J,eff));res <- data.frame(test='global proportional odds score',statistic=st,df=length(a),p_value=pchisq(st,length(a),lower.tail=FALSE))
 for(j in 1:P){idx <- j+c(0,P,2*P);v<-drop(t(eff[idx])%*%solve(J[idx,idx],eff[idx]));res<-rbind(res,data.frame(test=paste('term',colnames(X)[j]),statistic=v,df=3,p_value=pchisq(v,3,lower.tail=FALSE)))}
 res$log10_p_value <- pchisq(res$statistic,res$df,lower.tail=FALSE,log.p=TRUE)/log(10)
 write_table(res,paste0(tag,'_proportional_odds_score'))
 saveRDS(list(score=U,information=I,transformation=A,efficient_score=eff,efficient_information=J),file.path(out,'models',paste0(tag,'_po_score.rds')))
 res
}
fit_analysis <- function(d,tag) {
 cat('Fitting',tag,nrow(d),'products\n');flush.console()
 ff <- capture_fit(polr(form,d,method='logistic',Hess=TRUE,control=list(maxit=5000,reltol=1e-12)))
 f <- ff$fit;V <- vcov(f);b <- coef(f);X <- model.matrix(form,d)[,-1,drop=FALSE];P<-length(b)
 # Repeat from fitted values at tighter tolerance to check solution stability.
 rr <- capture_fit(polr(form,d,method='logistic',Hess=TRUE,start=c(b+0.1*sin(seq_along(b)),f$zeta+0.1),control=list(maxit=5000,reltol=1e-13)))
 eig <- eigen(f$Hessian,symmetric=TRUE,only.values=TRUE)$values
 se <- sqrt(diag(V))[names(b)];ct <- data.frame(term=names(b),estimate=b,SE=se,OR=exp(b),CI_low=exp(b-1.96*se),CI_high=exp(b+1.96*se),z=b/se,p_value=2*pnorm(-abs(b/se)),row.names=NULL)
 write_table(ct,paste0(tag,'_coefficients'))
 write_table(data.frame(threshold=names(f$zeta),estimate=f$zeta,SE=sqrt(diag(V))[names(f$zeta)]),paste0(tag,'_thresholds'))
 write_table(data.frame(term=rownames(V),V,check.names=FALSE),paste0(tag,'_covariance'))
 cc <- list();ii<-0
 for(cue in c('organic','no_added_sugar'))for(cat in cats){L<-setNames(rep(0,P),names(b));L[cue]<-1;if(cat!=cats[1])L[paste0(cue,':category',cat)]<-1
  e<-sum(L*b);s<-sqrt(drop(t(L)%*%V[names(b),names(b)]%*%L));ii<-ii+1
  cc[[ii]]<-data.frame(cue=cue,category=cat,log_OR=e,SE=s,OR=exp(e),CI_low=exp(e-1.96*s),CI_high=exp(e+1.96*s),z=e/s,p_value=2*pnorm(-abs(e/s)))
 }
 cc<-do.call(rbind,cc);write_table(cc,paste0(tag,'_category_cue_contrasts'))
 ints<-list();for(cue in c('organic','no_added_sugar','both')){idx<-if(cue=='both')grep(':',names(b)) else grep(paste0('^',cue,':'),names(b));L<-diag(P)[idx,,drop=FALSE];ints[[cue]]<-cbind(cue=cue,wald(b,V[names(b),names(b)],L))}
 ints<-do.call(rbind,ints);write_table(ints,paste0(tag,'_interaction_wald'))
 # Numerical derivative of the negative log likelihood on the natural threshold scale.
 nll<-function(theta){eta<-drop(X%*%theta[1:P]);cum<-sapply(theta[P+1:4],function(z)plogis(z-eta));pr<-cbind(cum,1)-cbind(0,cum);-sum(log(pr[cbind(seq_len(nrow(d)),as.integer(d$grade))]))}
 theta<-c(b,f$zeta);grad<-sapply(seq_along(theta),function(j){up<-dn<-theta;up[j]<-up[j]+1e-5;dn[j]<-dn[j]-1e-5;(nll(up)-nll(dn))/2e-5})
 # Verify predicted cumulative odds ratios at all four cutoffs for each contrast.
 signrows<-list();j<-0
 for(i in seq_len(nrow(cc))){nd<-d[rep(1,2),,drop=FALSE];nd$category<-factor(rep(cc$category[i],2),levels=cats);nd$organic<-0L;nd$no_added_sugar<-0L;nd[[cc$cue[i]]]<-0:1
  pr<-predict(f,nd,type='probs');cp<-t(apply(pr,1,cumsum))[,1:4];odds<-(1-cp)/cp;rat<-odds[2,]/odds[1,];stopifnot(max(abs(log(rat)-cc$log_OR[i]))<1e-8)
  j<-j+1;signrows[[j]]<-data.frame(cue=cc$cue[i],category=cc$category[i],cutoff=LETTERS[1:4],predicted_worse_odds_ratio=rat,exp_contrast=cc$OR[i])
 };write_table(do.call(rbind,signrows),paste0(tag,'_sign_verification'))
 sparse<-list();j<-0
 for(cat in cats)for(cue in c('organic','no_added_sugar'))for(k in 1:4){q<-d[d$category==cat,];tab<-table(factor(q[[cue]],levels=0:1),factor(as.integer(q$grade)>k,levels=c(FALSE,TRUE)));j<-j+1;sparse[[j]]<-data.frame(category=cat,cue=cue,cutoff=paste0(LETTERS[k],' | ',LETTERS[k+1]),untagged_better=tab[1,1],untagged_worse=tab[1,2],tagged_better=tab[2,1],tagged_worse=tab[2,2],min_cell=min(tab),zero_cell=any(tab==0),cell_under_5=any(tab<5))}
 sparse<-do.call(rbind,sparse);write_table(sparse,paste0(tag,'_cumulative_sparse_cells'))
 joint<-as.data.frame(table(d$category,d$organic,d$no_added_sugar,d$grade));names(joint)<-c('category','organic','no_added_sugar','grade','n');write_table(joint,paste0(tag,'_joint_grade_cells'))
 # Binary cutoff models are diagnostic only, same covariates. Flag unstable estimates.
 binary<-list();binaryfits<-list();bw<-character()
 for(k in 1:4){d$worse<-as.integer(d$grade)>k;gg<-capture_fit(glm(update(form,worse~.),data=d,family=binomial(),control=glm.control(maxit=200,epsilon=1e-10)));g<-gg$fit;binaryfits[[k]]<-g;if(length(gg$warnings))bw<-c(bw,paste(LETTERS[k],gg$warnings));co<-coef(summary(g));binary[[k]]<-data.frame(cutoff=LETTERS[k],term=rownames(co),estimate=co[,1],SE=co[,2],OR=exp(co[,1]),converged=g$converged,unstable=abs(co[,1])>10|co[,2]>5,row.names=NULL)}
 write_table(do.call(rbind,binary),paste0(tag,'_cutoff_logit_diagnostics'));saveRDS(binaryfits,file.path(out,'models',paste0(tag,'_cutoff_models.rds')))
 po<-po_score(f,d,X,tag)
 info<-list(analysis=tag,N=nrow(d),outcome=if(tag=='primary')'original exported grade; algorithm unresolved' else 'conditional 2023 arithmetic; not fully verified or harmonized',method='MASS::polr logistic; optim BFGS',convergence=f$convergence,optimizer_evaluations=f$niter,controls=list(maxit=5000,reltol=1e-12),logLik=as.numeric(logLik(f)),AIC=AIC(f),parameter_count=length(theta),design_rank=qr(X)$rank,hessian_min_eigenvalue=min(eig),hessian_condition=max(eig)/min(eig),max_abs_numerical_gradient=max(abs(grad)),gradient_per_product=max(abs(grad))/nrow(d),refit_convergence=rr$fit$convergence,refit_max_parameter_change=max(abs(c(coef(rr$fit),rr$fit$zeta)-theta)),refit_logLik_change=as.numeric(logLik(rr$fit)-logLik(f)),max_abs_slope=max(abs(b)),max_slope_SE=max(se),flag_abs_beta_over_10=any(abs(b)>10),flag_SE_over_5=any(se>5),min_fitted_grade_probability=min(f$fitted.values),max_fitted_grade_probability=max(f$fitted.values),warnings=unique(c(ff$warnings,rr$warnings)),binary_warnings=bw,sparse_marginal_cutoffs_under_5=sum(sparse$cell_under_5),sparse_marginal_cutoffs_zero=sum(sparse$zero_cell),joint_grade_zero_cells=sum(joint$n==0),limitation=limitation)
 write_json(info,file.path(out,paste0(tag,'_fit_diagnostics.json')),pretty=TRUE,auto_unbox=TRUE,digits=15)
 saveRDS(f,file.path(out,'models',paste0(tag,'_polr.rds')));saveRDS(rr$fit,file.path(out,'models',paste0(tag,'_polr_refit.rds')))
 stopifnot(f$convergence==0,rr$fit$convergence==0,all(is.finite(V)),min(eig)>0,info$refit_max_parameter_change<.01,info$gradient_per_product<1e-5)
 list(fit=f,contrasts=cc,po=po,info=info,interactions=ints,data=d)
}
primary<-fit_analysis(prepare(p,p$nutriscore_grade),'primary')
idx<-match(p$code,h$code);g<-h$conditional_recomputed_grade_2023[idx];ok<-!is.na(g)&g!='';stopifnot(sum(ok)==11379)
sensitivity<-fit_analysis(prepare(p[ok,],g[ok]),'conditional_2023')
comp<-merge(primary$contrasts,sensitivity$contrasts,by=c('cue','category'),suffixes=c('_primary','_conditional_2023'));comp$same_direction<-sign(comp$log_OR_primary)==sign(comp$log_OR_conditional_2023);write_table(comp,'sensitivity_direction_magnitude')
write_table(data.frame(category=cats,primary_N=as.integer(table(primary$data$category)),conditional_N=as.integer(table(sensitivity$data$category))),'sensitivity_category_counts')
capture.output(sessionInfo(),file=file.path(out,'sessionInfo.txt'))
saveRDS(list(primary=primary$info,sensitivity=sensitivity$info,formula=form,category_levels=cats,outcome_levels=LETTERS[1:5]),file.path(out,'models','analysis_specification.rds'))
cat('Both fits complete\n');print(primary$contrasts);print(primary$po[1,]);print(sensitivity$contrasts)

# Figures: vector PDF and high-resolution PNG.
palette<-c('#087F5B','#86B84C','#F2CC4D','#EF9250','#C84443')
draw1<-function(){
 par(mfrow=c(2,4),mar=c(4,3.3,3.0,.7),oma=c(5,0,5,0),family='sans',las=1,cex=.95)
 for(cue in c('organic','no_added_sugar'))for(cat in cats){q<-primary$data[primary$data$category==cat,];ta<-table(q$grade,factor(q[[cue]],levels=0:1));pp<-prop.table(ta,2)*100
  bp<-barplot(pp,col=palette,border=NA,ylim=c(0,100),axes=FALSE,names.arg=c('Untagged','Tagged'),space=.35,cex.names=.95)
  axis(2,at=seq(0,100,25),labels=paste0(seq(0,100,25),'%'),cex.axis=.8,tck=-.02);box(bty='l',col='#BCC4C9')
  for(j in 1:2){mid<-cumsum(pp[,j])-pp[,j]/2;for(k in 1:5)if(pp[k,j]>=7)text(bp[j],mid[k],sprintf('%.0f%%',pp[k,j]),cex=.85,col=if(k %in% c(1,5))'white' else '#172C3D')}
  title(main=labels[match(cat,cats)],cex.main=1.1,col.main='#172C3D',line=.6);mtext(paste0('n = ',format(colSums(ta),big.mark=',')),1,at=bp,line=2,cex=.78)
  if(cat==cats[1])mtext(if(cue=='organic')'ORGANIC TAG' else 'NO-ADDED-SUGAR TAG',3,line=2.3,adj=0,cex=.85,font=2,col='#226174')
 }
 mtext('Recorded cues and Nutri-Score distributions',outer=TRUE,side=3,line=2.7,cex=1.6,font=2,col='#172C3D')
 mtext('Full provisional France cohort · 17,275 products · within-group percentages',outer=TRUE,side=3,line=1.2,cex=.95)
 par(fig=c(0,1,0,1),new=TRUE,mar=rep(0,4),oma=rep(0,4));plot.new();legend('bottom',inset=.078,legend=c('A · most favorable','B','C','D','E · least favorable'),fill=palette,border=NA,horiz=TRUE,bty='n',cex=.9)
 text(.5,.04,'Original exported grades; algorithm version unresolved. Untagged means not recorded, not verified cue absence.',cex=.79,col='#425A69')
 text(.5,.017,'Fixed 24 September 2026 snapshot. Panels show marginal cue groups; the same products appear in both rows.',cex=.79,col='#425A69')
}
draw2<-function(){
 cc<-primary$contrasts;cols<-rep(c('#176B87','#AD4C2F'),each=4);yy<-c(9,8,7,6,4,3,2,1)
 par(mar=c(7,12,5,10),family='sans',las=1,xpd=NA)
 plot(1,1,type='n',log='x',xlim=c(.05,4),ylim=c(.4,10),axes=FALSE,xlab='',ylab='')
 abline(v=c(.05,.1,.25,.5,1,2,4),col='#E1E6EA',lwd=.7,xpd=FALSE);abline(v=1,col='#566775',lty=2,lwd=1.5,xpd=FALSE)
 segments(cc$CI_low,yy,cc$CI_high,yy,col=cols,lwd=2.4);points(cc$OR,yy,pch=rep(c(16,18),each=4),col=cols,cex=1.3)
 axis(1,at=c(.05,.1,.25,.5,1,2,4),labels=c('0.05','0.10','0.25','0.5','1','2','4'),cex.axis=.95)
 axis(2,at=yy,labels=rep(labels,2),tick=FALSE,cex.axis=1)
 text(.05,9.65,'ORGANIC TAG',adj=0,font=2,col=cols[1]);text(.05,4.65,'NO-ADDED-SUGAR TAG',adj=0,font=2,col=cols[5])
 text(4.35,9.65,'OR (95% CI)',adj=0,font=2,cex=.95)
 text(4.35,yy,sprintf('%.2f (%.2f-%.2f)',cc$OR,cc$CI_low,cc$CI_high),adj=0,cex=.93)
 title(main='Preliminary cue associations vary by food category',cex.main=1.35,col.main='#172C3D',line=3)
 mtext('Tagged versus untagged · adjusted for the other recorded cue · N = 17,275',3,line=1.5,cex=.95)
 mtext('Odds ratio for a less favorable Nutri-Score (log scale)',1,line=2.4,cex=1)
 mtext('OR < 1: more favorable association                         OR > 1: less favorable association',1,line=3.8,cex=.8)
 mtext('Original exported grades; algorithm version unresolved. Recorded tags are not image-validated cues.',1,line=4.9,cex=.76)
 mtext('95% model-based Wald CIs; exploratory, unadjusted for multiplicity. Proportional-odds diagnostics indicate lack of fit.',1,line=5.8,cex=.76)
}
for(fig in 1:2){fun<-if(fig==1)draw1 else draw2;w<-if(fig==1)13.5 else 11.5;ht<-if(fig==1)9 else 8.5;name<-file.path(out,'figures',paste0('figure_',fig))
 pdf(paste0(name,'.pdf'),width=w,height=ht,useDingbats=FALSE);fun();dev.off()
 # Cairo/SVG unavailable on this host; vector PDF and 300-dpi PNG are provided.
 png(paste0(name,'.png'),width=w,height=ht,units='in',res=300,type='quartz');fun();dev.off()
}
writeLines(c('Figure 1. Descriptive Nutri-Score distributions. Bars show A–E proportions within each category and recorded cue status. Each product appears once per cue panel; cue panels overlap. Sample sizes are printed below bars. A is most favorable and E least favorable.',
 'Figure 2. Preliminary proportional-odds associations. Category-specific odds ratios compare tagged with untagged products, conditional on the other recorded cue. The model includes category indicators and interactions of each cue with category, with cereals and untagged as references. OR>1 indicates greater cumulative odds of a less favorable grade. Bars are model-based 95% Wald confidence intervals. The proportional-odds assumption is not supported; these common ORs are preliminary summaries rather than reliable cutoff-invariant effects.',limitation),file.path(out,'FIGURE_CAPTIONS.txt'))
