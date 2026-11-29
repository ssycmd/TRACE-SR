#!/usr/bin/env Rscript
# Backend called only after the Python runner validates data, plan and sources.
args <- commandArgs(trailingOnly=TRUE)
if (!(length(args) %in% c(4,5))) stop('input.csv output_dir measure method required')
if (!requireNamespace('metafor', quietly=TRUE)) stop('Install the R metafor package explicitly before using pairwise MA')
input <- args[1]; out <- args[2]; measure <- args[3]; method <- args[4]
single <- length(args)==5 && args[5]=='single_study'
options(digits=17)
d <- read.csv(input, stringsAsFactors=FALSE, check.names=FALSE)
if (measure %in% c('OR','RR','RD')) {
  e <- metafor::escalc(measure=measure, ai=d$treatment_events,
    bi=d$treatment_total-d$treatment_events,ci=d$control_events,
    di=d$control_total-d$control_events,add=0,to='none',data=d)
} else {
  e <- metafor::escalc(measure=measure,m1i=d$treatment_mean,m2i=d$control_mean,
    sd1i=d$treatment_sd,sd2i=d$control_sd,n1i=d$treatment_total,n2i=d$control_total,
    correct=TRUE,vtype='LS',data=d)
}
if (any(!is.finite(e$yi)) || any(!is.finite(e$vi)) || any(e$vi<=0)) stop('Nonpositive or nonfinite sampling variance; specialist handling required')
if (single && nrow(d)!=1) stop('single-study calculation requires one input')
fit <- if (single) NULL else metafor::rma.uni(yi=e$yi,vi=e$vi,method=method,test='z',level=95)
ratio <- measure %in% c('OR','RR')
transform <- if (ratio) exp else identity
z <- qnorm(0.975)
e$effect <- transform(e$yi); e$ci_lower <- transform(e$yi-z*sqrt(e$vi)); e$ci_upper <- transform(e$yi+z*sqrt(e$vi))
e$weight_percent <- if (single) 100 else as.numeric(weights(fit))
write.csv(e,file.path(out,'study_effects.csv'),row.names=FALSE,na='')
result <- if (single) data.frame(k=1,measure=measure,method='single_study_not_MA',inference='normal_z_95CI',
  analysis_scale=if(ratio) 'log_ratio' else 'difference',estimate_analysis=e$yi,se=sqrt(e$vi),ci_lower_analysis=e$yi-z*sqrt(e$vi),ci_upper_analysis=e$yi+z*sqrt(e$vi),
  estimate=e$effect,ci_lower=e$ci_lower,ci_upper=e$ci_upper,p_value=2*pnorm(-abs(e$yi/sqrt(e$vi))),
  tau2=0,Q=0,Q_df=0,Q_p=1,I2=0,H2=1,heterogeneity_status='not_estimable_single_study') else data.frame(k=fit$k,measure=measure,method=method,inference='normal_z_95CI',
  analysis_scale=if (ratio) 'log_ratio' else 'difference',
  estimate_analysis=as.numeric(fit$b),se=fit$se,ci_lower_analysis=fit$ci.lb,ci_upper_analysis=fit$ci.ub,
  estimate=transform(as.numeric(fit$b)),ci_lower=transform(fit$ci.lb),ci_upper=transform(fit$ci.ub),
  p_value=fit$pval,tau2=fit$tau2,Q=fit$QE,Q_df=fit$k-1,Q_p=fit$QEp,I2=fit$I2,H2=fit$H2)
write.csv(result,file.path(out,'pooled.csv'),row.names=FALSE)
capture.output(sessionInfo(),file=file.path(out,'sessionInfo.txt'))
capture.output(if(single) print(e) else print(fit),file=file.path(out,'model_summary.txt'))
write.csv(data.frame(R=as.character(getRversion()),metafor=as.character(utils::packageVersion('metafor'))),file.path(out,'runtime.csv'),row.names=FALSE)
saveRDS(if(single) list(status='single_study_effect_not_fitted_meta_model',effect=e) else fit,file.path(out,'model.rds'))
draw <- function() {
  if (single) {
    metafor::forest(e$yi,vi=e$vi,slab=d$study_id,atransf=if(ratio) exp else NULL,
       xlab=paste(measure,'single-study effect; not MA'),main=paste(unique(d$data_mode),'single-study estimate; heterogeneity not estimable'),cex=0.85)
  } else metafor::forest(fit,slab=d$study_id,atransf=if (ratio) exp else NULL,
    xlab=paste(measure, '(treatment vs control)'),mlab=paste(method,'inverse-variance pooled estimate'),
    main=paste(unique(d$data_mode),'pairwise meta-analysis'),cex=0.85)
}
width <- 10; height <- max(5,2.5+0.35*nrow(d))
grDevices::pdf(file.path(out,'forest.pdf'),width=width,height=height); draw(); grDevices::dev.off()
