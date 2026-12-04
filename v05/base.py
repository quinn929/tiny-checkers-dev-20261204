A0='status'
o='game'
n=len
m=min
l=enumerate
c=True
b=max
a=tuple
C=range
import json as p,os,sys,urllib.request
q=os.environ.get('MAKEFUN_ENV_URL')
B,T=1,-1
A1,A2=100,130
A3=100000
Q=10**9
d=72340172838076673
A4=d<<1
A5=d<<6
A6=0x8080808080808080
A7=255
A8=65280
AN=255<<16
AO=255<<40
A9=255<<48
AA=255<<56
K=~A9&~AA
L=~A7&~A8
M=~d&~A4
N=~A5&~A6
r=[[(),()]for A in C(64)]
R=[()]*64
for D in C(8):
	for A in C(8):
		if D+A&1:continue
		E=D*8+A;AB=[];AP=[];s=[]
		for(t,u)in((-1,-1),(-1,1),(1,-1),(1,1)):
			e,f=D+t,A+u
			if 0<=e<8 and 0<=f<8:
				AB.append(e*8+f);g,h=D+2*t,A+2*u
				if 0<=g<8 and 0<=h<8:s.append((1<<e*8+f,1<<g*8+h,g*8+h))
		R[E]=a(s);r[E]=a(B*8+C for(E,F)in((1,-1),(1,1))for(B,C)in((D+E,A+F),)if 0<=B<8 and 0<=C<8),a(B*8+C for(E,F)in((-1,-1),(-1,1))for(B,C)in((D+E,A+F),)if 0<=B<8 and 0<=C<8)
U=[[a((A,1<<A)for A in r[A][B])for B in(0,1)]for A in C(64)]
AC=[U[A][0]+U[A][1]for A in C(64)]
def i(s):return(int(s[1])-1)*8+(ord(s[0])-97)
def AQ(s):return'abcdefgh'[s&7]+str((s>>3)+1)
def AD(text):
	A=text;E=F=G=0
	for(I,C)in l(A.split()[0]):
		H,J=divmod(I,4);K=2*J+(H&1);L=H*8+K;D=1<<L
		if C in'bB':E|=D
		if C in'wW':F|=D
		if C in'BW':G|=D
	return E,F,G,B if A.split()[1]=='b'else T,int(A.split()[2])
def AR(side,king):
	C=[]
	if king:
		for(F,G,A)in R[E]:C.append((over,A))
	else:
		for(F,G,A)in R[E]:
			D=(A>>3)-(E>>3)
			if side==B and D>0 or side==T and D<0:C.append((over,A))
	return C
def v(start,cur,them,occ,cap,side,king,out):
	I=out;H=king;G=cap;F=cur;E=start;A=side;J=False
	for(C,M,D)in R[F]:
		if not them&C or occ&M:continue
		K=(D>>3)-(F>>3)
		if not H and(A==B and K<0 or A==T and K>0):continue
		J=c;N=them&~C;O=occ&~C;L=G|C
		if not H and D>>3==(7 if A==B else 0):I.append(E|D<<6|L<<12)
		else:v(E,D,N,O,L,A,H,I)
	if not J and G:I.append(E|F<<6|G<<12)
def AE(b,w,k,side):
	C=side;G=b if C==B else w;H=w if C==B else b;I=b|w;E=[];A=G
	while A:D=A&-A;F=D.bit_length()-1;A-=D;v(F,F,H,I,0,C,k&D!=0,E)
	return E
def AF(b,w,k,side):
	G=b if side==B else w;H=b|w;E=[];A=G
	while A:
		D=A&-A;C=D.bit_length()-1;A-=D
		if k&D:F=AC[C]
		else:F=U[C][0]if side==B else U[C][1]
		for(I,J)in F:
			if not H&J:E.append(C|I<<6)
	return E
def AG(b,w,k,side):
	A=side
	if AH(b if A==B else w,w if A==B else b,k,A,b|w):return AE(b,w,k,A)
	return AF(b,w,k,A)
def AH(us,them,k,side,occ):
	C=them;F=us&~k;E=us&k
	if side==B:A=(F&K&M)<<7;D=(A&C)<<7;A=(F&K&N)<<9;D|=(A&C)<<9;A=(E&K&M)<<7;D|=(A&C)<<7;A=(E&K&N)<<9;D|=(A&C)<<9;A=(E&L&N)>>7;D|=(A&C)>>7;A=(E&L&M)>>9;D|=(A&C)>>9
	else:A=(F&L&N)>>7;D=(A&C)>>7;A=(F&L&M)>>9;D|=(A&C)>>9;A=(E&L&N)>>7;D|=(A&C)>>7;A=(E&L&M)>>9;D|=(A&C)>>9;A=(E&K&M)<<7;D|=(A&C)<<7;A=(E&K&N)<<9;D|=(A&C)<<9
	return D&~occ!=0
def x(b,w,k,side,mv):
	E=side;G=mv&63;F=mv>>6&63;A=mv>>12;C=1<<G;D=1<<F;H=k&C!=0
	if E==B:b=b&~C&~A|D;w&=~A
	else:w=w&~C&~A|D;b&=~A
	k&=~A
	if H:k=k&~C|D
	elif E==B and F>=56 or E==T and F<8:k|=D
	return b,w,k
V=[0]*64
W=[0]*64
AI=0,0,2,4,7,11,16,0
for E in C(64):D,A=E>>3,E&7;V[E]=AI[D]+(3 if 2<=A<=5 and 2<=D<=5 else 0)-(1 if A in(0,7)else 0)+((8 if A in(2,6)else 4 if A==4 else 0)if D==0 else 0);W[E]=3*(m(A,7-A)+m(D,7-D))-6
def X(pst,mirror=False):
	A=[[0]*256 for A in C(8)]
	for B in C(8):
		for D in C(256):
			E=0
			for F in C(8):
				if D>>F&1:G=B*8+F;E+=pst[63-G]if mirror else pst[G]
			A[B][D]=E
	return A
F=X(V)
G=X(W)
H=X(V,c)
I=X(W,c)
def y(b,w,k,side):A=b&~k;C=b&k;D=w&~k;E=w&k;J=A1*(A.bit_count()-D.bit_count())+A2*(C.bit_count()-E.bit_count());L=F[0][A&255]+F[1][A>>8&255]+F[2][A>>16&255]+F[3][A>>24&255]+F[4][A>>32&255]+F[5][A>>40&255]+F[6][A>>48&255]+F[7][A>>56&255]+G[0][C&255]+G[1][C>>8&255]+G[2][C>>16&255]+G[3][C>>24&255]+G[4][C>>32&255]+G[5][C>>40&255]+G[6][C>>48&255]+G[7][C>>56&255]-H[0][D&255]-H[1][D>>8&255]-H[2][D>>16&255]-H[3][D>>24&255]-H[4][D>>32&255]-H[5][D>>40&255]-H[6][D>>48&255]-H[7][D>>56&255]-I[0][E&255]-I[1][E>>8&255]-I[2][E>>16&255]-I[3][E>>24&255]-I[4][E>>32&255]-I[5][E>>40&255]-I[6][E>>48&255]-I[7][E>>56&255];M=b.bit_count()+w.bit_count();K=J+L+J*(24-M)//96;return K if side==B else-K
S={}
O=0
j=0
Y=[[0,0]for A in C(64)]
Z={}
class z(Exception):0
def AJ(moves,ttmove,ply,caps,k,side):
	C=ttmove;A=moves
	if caps:
		A.sort(key=lambda m:-(((m>>12).bit_count()<<2)+(m>>12&k).bit_count()))
		if C in A:A.remove(C);A.insert(0,C)
		return A
	H,I=Y[ply];E=Z;F=V;G=W
	def D(m):
		if m==C:return-10000
		if m==H:return-9000
		if m==I:return-8000
		A=m&63;D=m>>6&63
		if not k>>A&1 and(D>=56 if side==B else D<8):return-7000-E.get(m,0)//4
		if k&1<<A:return-(G[D]-G[A])-E.get(m,0)//4
		return-(F[D]-F[A])*2-E.get(m,0)//4
	A.sort(key=D);return A
def P(b,w,k,side,depth,alpha,beta,quiet,ply):
	M=None;L=quiet;H=beta;E=side;D=ply;C=alpha;B=depth;global O;O+=1
	if O>j:raise z
	if L>=40 or D>=400:return 0
	N=b|w<<64|k<<128|(E>0)<<192|L<<193;A=S.get(N)if B>0 else M;R=-1
	if A is not M:
		R=A[3]
		if A[0]>=B:
			if A[1]==0 or A[1]==1 and A[2]>=H or A[1]==2 and A[2]<=C:return A[2]
	J=AG(b,w,k,E)
	if not J:return-A3+D
	K=J[0]>>12!=0
	if B==1 and not K and D:
		a=y(b,w,k,E)
		if a+120<=C:return a
	if B<=0 and not K:return y(b,w,k,E)
	if B<=0:
		B=1
		if A is M:
			A=S.get(N)
			if A is not M:
				R=A[3]
				if A[0]>=B:
					if A[1]==0 or A[1]==1 and A[2]>=H or A[1]==2 and A[2]<=C:return A[2]
	AJ(J,R,D,K,k,E);c=C;F=-Q;d=J[0]
	for(e,I)in l(J):
		T,U,V=x(b,w,k,E,I);W=L if I>>12 else L+1;X=B-1
		if e==0:G=-P(T,U,V,-E,X,-H,-C,W,D+1)
		else:
			f=1 if not K and e>=4 and B>=3 else 0;G=-P(T,U,V,-E,X-f,-C-1,-C,W,D+1)
			if G>C:G=-P(T,U,V,-E,X,-H,-C,W,D+1)
		if G>F:F=G;d=I
		if G>C:C=G
		if C>=H:
			if not K:Y[D][1]=Y[D][0];Y[D][0]=I;Z[I]=Z.get(I,0)+B*B
			break
	g=0 if F>c and F<H else 2 if F<=c else 1;S[N]=B,g,F,d;return F
k=40000000
def AK(g):A=24-g[o];return b(2000,m(40000,k//b(1,A*50+(400-g['plies'])//2)))
def AL(state,legal,budget):
	global O,j,k
	if n(S)>200000:S.clear();Z.clear()
	X,Y,a,N,T=state;B=[]
	for F in legal:
		U=i(F[:2]);b=i(F[-2:]);J=0;V=U
		for G in C(2,n(F),2):
			W=i(F[G:G+2])
			for(c,h,d)in R[V]:
				if d==W:J|=c;break
			V=W
		H=U|b<<6|J<<12;e,f,g=x(X,Y,a,N,H);B.append((F,H,(e,f,g,-N,T if J else T+1)))
	if n(B)==1:return B[0][0]
	O=0;j=budget;K=B[0][0];I=[A[1:]for A in B]
	for L in C(1,20):
		try:
			D=-Q;M=[]
			for(G,(H,A))in l(I):
				if G==0:E=-P(*A[:3],A[3],L-1,-Q,Q,A[4],1)
				else:
					E=-P(*A[:3],A[3],L-1,-D-1,-D,A[4],1)
					if E>D:E=-P(*A[:3],A[3],L-1,-Q,-D,A[4],1)
				M.append((E,H))
				if E>D:D=E
			M.sort(key=lambda x:-x[0]);K=M[0][1];I=[(A,B)for(A,B)in I];I.sort(key=lambda x:0 if x[0]==K else 1)
		except z:break
	k-=O;return next(A for(A,B,C)in B if B==K)
def w(path,body):
	A=urllib.request.Request(q+path,data=p.dumps(body).encode(),headers={'content-type':'application/json'})
	with urllib.request.urlopen(A)as B:return p.load(B)
if __name__=='__main__':
	if not q:sys.exit('MAKEFUN_ENV_URL is not set')
	while c:
		J=w('/game',{})
		if J[A0]=='done':break
		while J[A0]=='your_move':AM=AD(J['position']);J=w('/move',{o:J[o],'move':AL(AM,J['legal_moves'],AK(J))})