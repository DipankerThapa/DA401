out<-'data/partial_po';d<-read.csv(file.path(out,'tables','cutoff_cue_associations.csv'))
cats<-c('breakfast_cereals','yogurts','bars','packaged_snacks');labs<-c('Breakfast cereals','Yogurts','Bars','Packaged snacks')
draw<-function(){
 par(mfrow=c(2,4),mar=c(3.7,4.9,3.3,.7),oma=c(6,0,4.2,0),family='sans',las=1,cex=1)
 for(cue in c('organic','no_added_sugar'))for(cat in cats){
  q<-d[d$cue==cue&d$category==cat,];col<-if(cue=='organic')'#176B87' else '#AD4C2F'
  plot(1,1,type='n',log='x',xlim=c(.02,5),ylim=c(.5,4.5),axes=FALSE,xlab='',ylab='')
  abline(v=c(.03,.1,.3,1,3),col='#E1E6EA',lwd=.7);abline(v=1,col='#566775',lty=2,lwd=1.3)
  yy<-4:1;good<-!is.na(q$OR)
  segments(q$CI_low[good],yy[good],q$CI_high[good],yy[good],col=col,lwd=2)
  points(q$OR[good],yy[good],pch=if(cue=='organic')16 else 18,col=col,cex=1.15)
  if(any(!good))text(.23,yy[!good],'Not estimable',col='#64727B',cex=.8)
  axis(1,at=c(.03,.1,.3,1,3),labels=c('0.03','0.1','0.3','1','3'),cex.axis=.82,tck=-.02)
  axis(2,at=yy,labels=c('A | B-E','A-B | C-E','A-C | D-E','A-D | E'),tick=FALSE,cex.axis=.85)
  title(main=labs[match(cat,cats)],line=.7,cex.main=1.12,col.main='#172C3D')
  if(cat==cats[1])mtext(if(cue=='organic')'ORGANIC TAG' else 'NO-ADDED-SUGAR TAG',3,line=2.5,adj=0,font=2,cex=.82,col=col)
  mtext('Odds ratio (log scale)',1,line=2.2,cex=.8)
 }
 mtext('Cue associations depend on the Nutri-Score cutoff',3,outer=TRUE,line=1.8,font=2,cex=1.5,col='#172C3D')
 mtext('Generalized ordered-logit diagnostic | Full provisional France cohort, N = 17,275',3,outer=TRUE,line=.7,cex=.95)
 par(fig=c(0,1,0,1),new=TRUE,mar=rep(0,4),oma=rep(0,4),cex=1);plot.new();plot.window(xlim=c(0,1),ylim=c(0,1),xaxs='i',yaxs='i')
 notes<-c('Tagged versus untagged, adjusting for the other recorded cue. OR > 1: greater odds of the less favorable, right-hand grade group.',
 'Points and bars: diagnostic ORs and approximate 95% identifiable-block Wald intervals. No finite full-model MLE; yogurt endpoints separate.',
 'Original exported Nutri-Score; algorithm version unresolved. Fixed 24 September 2026 snapshot. No grade collapsing.',
 'Recorded OFF tags are not image-validated package claims; untagged does not establish absence. Not estimable results are intentionally omitted.')
 for(i in 1:4)text(.5,.082-(i-1)*.020,notes[i],cex=.78,col='#425A69')
}
pdf(file.path(out,'figures','cutoff_associations.pdf'),width=14,height=9,useDingbats=FALSE);draw();dev.off()
png(file.path(out,'figures','cutoff_associations.png'),width=14,height=9,units='in',res=300,type='quartz');draw();dev.off()
