# Exploratory partial and generalized ordered-logit models.
# Run from project root: Rscript code/partial_po.R
# Base-R constrOptim enforces noncrossing logits on all 16 observed covariate patterns.
library(MASS);library(jsonlite)
options(warn=1,digits=12)
out<-'data/partial_po';for(d in c('tables','models','figures'))dir.create(file.path(out,d),recursive=TRUE,showWarnings=FALSE)
write_tab<-function(x,n)write.csv(x,file.path(out,'tables',paste0(n,'.csv')),row.names=FALSE,na='')
p<-read.csv(gzfile('data/processed/primary_analysis_provisional.csv.gz'),colClasses='character')
cats<-c('breakfast_cereals','yogurts','bars','packaged_snacks');labs<-c('Breakfast cereals','Yogurts','Bars','Packaged snacks')
p$category<-factor(p$category,levels=cats);p$organic<-as.integer(p$organic_cue);p$no_added_sugar<-as.integer(p$no_added_sugar_cue);p$grade<-ordered(toupper(p$nutriscore_grade),levels=LETTERS[1:5])
stopifnot(nrow(p)==17275,!anyNA(p$grade))
form<-~organic+no_added_sugar+category+organic:category+no_added_sugar:category
patterns<-expand.grid(organic=0:1,no_added_sugar=0:1,category=cats);patterns$category<-factor(patterns$category,levels=cats)
X<-model.matrix(form,patterns);nm<-colnames(X);J<-ncol(X)
C<-t(sapply(1:16,function(i)tabulate(as.integer(p$grade[p$organic==patterns$organic[i]&p$no_added_sugar==patterns$no_added_sugar[i]&p$category==patterns$category[i]]),5)))
stopifnot(sum(C)==17275,J==12)
po<-readRDS('data/early_inference/models/primary_polr.rds')
saved<-read.csv('data/early_inference/tables/primary_proportional_odds_score.csv');terms<-saved[-1,];terms$term<-sub('^term ','',terms$test)
# Exploratory threshold .01 plus substantive cutoff evidence; not a confirmatory selection procedure.
parallel<-c('no_added_sugar:categoryyogurts','no_added_sugar:categorypackaged_snacks')
terms$decision<-ifelse(terms$term%in%parallel,'retain proportional provisionally','allow cutoff-specific slopes')
write_tab(terms,'term_selection')
map<-function(common){B<-matrix(0,J*4,0);names<-character();init<-numeric()
 for(j in 1:J){if(nm[j]%in%common){v<-numeric(J*4);v[j+J*(0:3)]<-1;B<-cbind(B,v);names<-c(names,nm[j]);init<-c(init,coef(po)[nm[j]])}else for(k in 1:4){v<-numeric(J*4);v[j+J*(k-1)]<-1;B<-cbind(B,v);names<-c(names,paste0(nm[j],'@',LETTERS[k]));init<-c(init,if(j==1)-po$zeta[k] else coef(po)[nm[j]])}}
 colnames(B)<-names;list(B=B,start=unname(init))}
calc<-function(t,B,deriv=FALSE){M<-matrix(B%*%t,J,4);eta<-X%*%M;S<-plogis(eta);pr<-cbind(1,S)-cbind(S,0)
 if(!deriv){if(any(pr<=0&C>0)||any(pr< -1e-14))return(1e100);return(-sum(C[C>0]*log(pr[C>0])))}
 ratio<-matrix(0,16,5);good<-C>0;ratio[good]<-C[good]/pr[good];G<-matrix(0,J,4)
 for(k in 1:4)G[,k]<-crossprod(X,(ratio[,k]-ratio[,k+1])*S[,k]*(1-S[,k]))
 drop(crossprod(B,as.vector(G)))
}
checks<-list()
fit_one<-function(tag,common){cat('Fitting',tag,'\n');flush.console();mp<-map(common);B<-mp$B
 A<-matrix(0,48,J*4);for(k in 1:3)A[((k-1)*16+1):(k*16),]<-cbind(matrix(0,16,J*(k-1)),X,-X,matrix(0,16,J*(3-k)))
 ui<-A%*%B;ci<-rep(1e-8,48)
 fn<-function(t)calc(t,B);gr<-function(t)calc(t,B,TRUE)
 ww<-character();fit<-withCallingHandlers(constrOptim(mp$start,fn,gr,ui=ui,ci=ci,method='BFGS',mu=1e-7,control=list(maxit=6000,reltol=1e-12),outer.iterations=60,outer.eps=1e-9),warning=function(w){ww<<-c(ww,conditionMessage(w));invokeRestart('muffleWarning')})
 H<-optimHess(fit$par,fn,gr);ee<-eigen(H,symmetric=TRUE);V<-tryCatch(solve(H),error=function(e)matrix(NA,ncol(B),ncol(B)))
 full<-matrix(B%*%fit$par,J,4);eta<-X%*%full;S<-plogis(eta);pr<-cbind(1,S)-cbind(S,0)
 # Refit with tighter tolerances to check for separation.
 ref<-withCallingHandlers(constrOptim(fit$par,fn,gr,ui=ui,ci=ci,method='BFGS',mu=1e-8,control=list(maxit=6000,reltol=1e-13),outer.iterations=60,outer.eps=1e-10),warning=function(w){ww<<-c(ww,conditionMessage(w));invokeRestart('muffleWarning')})
 ng<-sapply(seq_along(fit$par),function(j){a<-b<-fit$par;a[j]<-a[j]+1e-5;b[j]<-b[j]-1e-5;(fn(a)-fn(b))/2e-5})
 info<-list(model=tag,N=sum(C),parameter_count=ncol(B),common_terms=common,cutoff_specific_terms=setdiff(nm,common),method='base R constrOptim / BFGS, analytic multinomial likelihood gradient',convergence=fit$convergence,message=fit$message,counts=fit$counts,outer_iterations=fit$outer.iterations,logLik=-fn(fit$par),refit_convergence=ref$convergence,refit_logLik=-fn(ref$par),refit_max_parameter_change=max(abs(ref$par-fit$par)),max_abs_gradient=max(abs(gr(fit$par))),analytic_numerical_gradient_difference=max(abs(ng-gr(fit$par))),min_hessian_eigenvalue=min(ee$values),max_hessian_eigenvalue=max(ee$values),hessian_condition=if(min(ee$values)>0)max(ee$values)/min(ee$values) else NA,max_abs_parameter=max(abs(fit$par)),min_ordering_slack=min(ui%*%fit$par-ci),min_grade_probability=min(pr),max_rowsum_error=max(abs(rowSums(pr)-1)),warnings=unique(ww),finite_unpenalized_MLE=FALSE,reason='No grade E yogurts: cutoff-specific yogurt E intercept can diverge; numerical stopping does not establish a finite MLE.',limitation='Exported grades, version unresolved; recorded tags, not image-validated presence/absence.')
 write_json(info,file.path(out,paste0(tag,'_diagnostics.json')),pretty=TRUE,auto_unbox=TRUE,digits=15)
 write_tab(data.frame(parameter=colnames(B),estimate=fit$par,SE=if(all(is.finite(V)))sqrt(pmax(0,diag(V))) else NA),paste0(tag,'parameters'))
 write_tab(cbind(patterns,pr),paste0(tag,'grade_probabilities'))
 obj<-list(fit=fit,refit=ref,B=B,H=H,V=V,full=full,X=X,C=C,patterns=patterns,info=info,ui=ui,ci=ci)
 saveRDS(obj,file.path(out,'models',paste0(tag,'.rds')));print(info[c('convergence','logLik','refit_max_parameter_change','min_hessian_eigenvalue','max_abs_parameter')]);obj
}
# Verify exact likelihood/gradient against the existing proportional-odds model first.
mp<-map(nm[-1]);stopifnot(abs(calc(mp$start,mp$B)+as.numeric(logLik(po)))<1e-6)
partial<-fit_one('partial_candidate',parallel)
cat('No finite partial-model estimate for the yogurt E cutoff; fitting the generalized diagnostic.\n')
general<-fit_one('generalized_diagnostic',character())
# Diagnostic contrast uncertainty from identifiable category blocks. Remove only
# the divergent E-yogurt nuisance block from information inversion, NOT outcomes/rows.
# Report no OR/CI for nonidentified yogurt E or separated yogurt no-added-sugar C.
# Category-specific parameterization: eta_k = a_category,k + b_org,category,k*org + b_nas,category,k*nas.
W<-matrix(0,48,48);cn<-character();ii<-0
for(k in 1:4)for(cat in cats)for(v in c('intercept','organic','no_added_sugar')){ii<-ii+1;cn[ii]<-paste(cat,v,LETTERS[k],sep='|');
 # Transformation from original full coefficients to this category-specific contrast.
 if(v=='intercept'){W[ii,1+J*(k-1)]<-1;if(cat!=cats[1])W[ii,match(paste0('category',cat),nm)+J*(k-1)]<-1}else{W[ii,match(v,nm)+J*(k-1)]<-1;if(cat!=cats[1])W[ii,match(paste0(v,':category',cat),nm)+J*(k-1)]<-1}
}
Fmap<-W%*%general$B;Winv<-solve(Fmap);theta<-drop(Fmap%*%general$fit$par);Hb<-t(Winv)%*%general$H%*%Winv
dropidx<-grep('yogurts.*\\|D$',cn);dropidx<-c(dropidx,which(cn=='yogurts|no_added_sugar|C'))
keep<-setdiff(1:48,dropidx);Vb<-matrix(NA,48,48);Vb[keep,keep]<-solve(Hb[keep,keep]);stopifnot(min(eigen(Hb[keep,keep],symmetric=TRUE,only.values=TRUE)$values)>0)
# Verify the identifiable estimates/intervals as separated probabilities tend to zero.
# These are numerical approximations to the boundary limit, not penalties or a new
# finite-MLE claim. All original five-grade likelihood cells and all products remain.
limits<-list();limitchecks<-list()
for(tail in c(25,35)){
 fixed<-theta;fixed[grep('yogurts.*\\|D$',cn)]<-0
 fixed[which(cn=='yogurts|intercept|D')]<- -2*tail
 fixed[which(cn=='yogurts|no_added_sugar|C')]<- -tail
 decode<-function(v){th<-fixed;th[keep]<-v;drop(Winv%*%th)}
 ff<-function(v)calc(decode(v),general$B)
 gg<-function(v)drop(t(Winv[,keep,drop=FALSE])%*%calc(decode(v),general$B,TRUE))
 cf<-fixed;cf[keep]<-0;u<-general$ui%*%Winv[,keep,drop=FALSE];ci<-general$ci-drop(general$ui%*%Winv%*%cf)
 rr<-constrOptim(fixed[keep],ff,gg,ui=u,ci=ci,method='BFGS',mu=1e-8,control=list(maxit=6000,reltol=1e-13),outer.iterations=60,outer.eps=1e-10)
 hh<-optimHess(rr$par,ff,gg);vv<-solve(hh)
 th<-fixed;th[keep]<-rr$par
 limits[[as.character(tail)]]<-list(theta=th,V=vv,H=hh,fit=rr,logLik=-ff(rr$par))
 limitchecks[[as.character(tail)]]<-data.frame(tail_magnitude=tail,logLik=-ff(rr$par),convergence=rr$convergence,max_gradient=max(abs(gg(rr$par))),min_eigenvalue=min(eigen(hh,symmetric=TRUE,only.values=TRUE)$values))
}
diff_est<-max(abs(limits[['25']]$theta[keep]-limits[['35']]$theta[keep]));diff_se<-max(abs(sqrt(diag(limits[['25']]$V))-sqrt(diag(limits[['35']]$V))))
stopifnot(diff_est<.001,diff_se<.001)
lc<-do.call(rbind,limitchecks);lc$max_finite_estimate_difference<-diff_est;lc$max_finite_SE_difference<-diff_se
write_tab(lc,'boundary_limit_stability');saveRDS(limits,file.path(out,'models','boundary_limit_checks.rds'))
theta<-limits[['35']]$theta;Vb[keep,keep]<-limits[['35']]$V
general$full<-matrix(general$B%*%Winv%*%theta,J,4)
rows<-list();ii<-0
for(cue in c('organic','no_added_sugar'))for(cat in cats)for(k in 1:4){ix<-match(paste(cat,cue,LETTERS[k],sep='|'),cn);e<-theta[ix];se<-sqrt(Vb[ix,ix]);unstable<-ix%in%dropidx||!is.finite(se)||se>5||abs(e)>10;ii<-ii+1
 rows[[ii]]<-data.frame(cue=cue,category=cat,cutoff=LETTERS[k],comparison=c('A versus B-E','A-B versus C-E','A-C versus D-E','A-D versus E')[k],log_OR=if(unstable)NA else e,SE=if(unstable)NA else se,OR=if(unstable)NA else exp(e),CI_low=if(unstable)NA else exp(e-1.96*se),CI_high=if(unstable)NA else exp(e+1.96*se),status=if(unstable)'not finitely estimable: separation / no E yogurts' else 'diagnostic identifiable-block Wald approximation',raw_log_OR=e)
}
res<-do.call(rbind,rows);write_tab(res,'cutoff_cue_associations');saveRDS(list(theta=theta,names=cn,information=Hb,covariance=Vb,nonfinite_indices=dropidx),file.path(out,'models','identifiable_block_inference.rds'))
# Confirm parameterization directly from predicted cumulative odds.
signerr<-0
for(i in 1:nrow(res)){r<-res[i,];if(is.na(r$OR))next;z<-patterns$category==r$category & patterns[[if(r$cue=='organic')'no_added_sugar' else 'organic']]==0;xx<-X[z,,drop=FALSE];od<-exp(xx%*%general$full[,match(r$cutoff,LETTERS[1:4])]);ord<-order(patterns[z,r$cue]);signerr<-max(signerr,abs(log(od[ord[2]]/od[ord[1]])-r$log_OR))}
write_json(list(nested_PO_logLik_error=abs(calc(mp$start,mp$B)+as.numeric(logLik(po))),sign_log_OR_max_error=signerr,identifiable_information_min_eigenvalue=min(eigen(Hb[keep,keep],symmetric=TRUE,only.values=TRUE)$values),note='Generalized diagnostic has boundary MLE; block covariance is a limiting local approximation, not regular full-model inference.'),file.path(out,'verification.json'),pretty=TRUE,auto_unbox=TRUE)
capture.output(sessionInfo(),file=file.path(out,'sessionInfo.txt'))
cat('Finished diagnostic alternative; no regular finite full-model MLE claimed.\n')
