import os, sys
if hasattr(os, "add_dll_directory") and os.path.isdir(r"C:\PF\msys64\mingw64\bin"):
    os.add_dll_directory(r"C:\PF\msys64\mingw64\bin")
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import genass2d
import superpose2d
import line2d
import panellib
import sourcepanel2d
import numpy
import matplotlib.pyplot as pylab
import easymesh

sourcepanel2d.constants.pi = numpy.pi
sourcepanel2d.constants_d.pid = 0.0

from panellib import ARRAY,ZEROS,ONES

if False:
    print(dir(genass2d))
    print(dir(line2d))

    print(genass2d.assgen_d.__doc__)

    print(superpose2d.superpose_d.__doc__)

    ##print(line2d.linegeo.__doc__)
    ##print(line2d.linegeo_d.__doc__)
    ##print(line2d.linegeo_d_d.__doc__)
    

# create geometry
# vertices in local/moving frame
N = 91
t = numpy.linspace(0.0, 2*numpy.pi, N)
x = 2.*numpy.cos(t)
z = 1.*numpy.sin(t)
nodes = ZEROS((N,2))
nodes[:,0] = x
nodes[:,1] = z

gref = ARRAY([0.0, 0.0, 0.0])

# connectivity
connect = numpy.zeros((N-1,2), int)
connect[:,0] = list(range(N-1))
connect[:,1] = numpy.fmod(connect[:,0]+1,N)
connect += 1

nnodeperloader = 2
nnodeperloaded = 2

# loaded and loader elements
iloaded = 1+numpy.array(list(range(N-1)), int)
iloader = 1+numpy.array(list(range(N-1)), int)

tloaded = 0.5
dtloaded = 0.0
ddtloaded = 0.0


fgeometry = line2d.linegeo_d_d
finfluence = sourcepanel2d.sourcepanel_d

# define motion of local/moving frame
X0 = 0.0
V0 = 7.0
A0 = 1.0
Omega0 = 10.0
Alpha0 = 0.0

X0 = 0.0
V0 = 7.0
A0 = 0.0
H = 1.0
omega = 2*numpy.pi
K = 0*numpy.pi/180.
L = 0*numpy.pi/180.
Omega = omega

time = 0.0

def solve(time,caseno):
    pref,vref,aref,theta_,omega_,alpha_ = panellib.oscillatingMotion(time,X0,V0,A0,H,omega,K,L,Omega)
    DCM = panellib.Euler321(0.0, theta_, 0.0)

    NODES,dNODES,ddNODES = panellib.computeNodeVelocities(DCM, pref, vref, aref, omega_, alpha_, gref, panellib.XZ2XYZ(nodes))
    # results are 3-dimensional ... convert to 2D (XZ plane)
    NODES = panellib.XYZ2XZ(NODES)
    dNODES = panellib.XYZ2XZ(dNODES)
    ddNODES = panellib.XYZ2XZ(ddNODES)

    sigma = ONES((N-1,))
    sigma = numpy.reshape(sigma, (N-1,1))
    sigmad = ZEROS((N-1,))
    sigmad = numpy.reshape(sigmad, (N-1,1))
    
    perturbtan = 0.0
    perturbnor = -0.0000000001
    

    print("calling genass2d.assgen_d")
    A,Ad,b,bd = genass2d.assgen_d(
        NODES,dNODES,dNODES,ddNODES,
        connect,nnodeperloader,nnodeperloaded,
        iloaded,iloader,
        tloaded,dtloaded,
        sigma,sigmad,
        fgeometry,
        finfluence,
        perturbtan,perturbnor)

    print("diagonal of A:")
    print(numpy.diag(A))

    sigma = numpy.linalg.solve(A,b)
    sigmad = numpy.linalg.solve(A,bd-numpy.dot(Ad,sigma))

    PVAL,dPVAL,ddPVAL,TVAL,dTVAL,ddTVAL,NVAL,dNVAL,ddNVAL,LVAL = panellib.panelsGeometry(NODES,dNODES,ddNODES,connect,iloaded,tloaded,dtloaded,ddtloaded,fgeometry)

    perturbnor = -0.0001 #100*perturbnor
    prob = PVAL + perturbnor*NVAL
    dprob = dPVAL + perturbnor*dNVAL

    vel,veld,phi,phid = superpose2d.superpose_d(finfluence,NODES,dNODES,connect,iloader,sigma,sigmad,prob,0*dprob,nnodeperloader)  # ,[nnode,nconnect,nmaxnodeperpanel,nloader,nsigmaperpanel,nprob,finfluence_d_extra_args]

    Cp = 0.5*numpy.sum(vel**2,1)+phid
    Cp = Cp/(0.5*(V0**2))

    fx = Cp*NVAL[:,0]*LVAL
    fy = Cp*NVAL[:,1]*LVAL

    FX = numpy.sum(fx)
    FY = numpy.sum(fy)

    PREF = numpy.tile(pref,(Cp.shape[0],1))
    PREF = PREF[:,[0,2]]

    DELTA = PVAL-PREF
    mom = fx*DELTA[:,1]-fy*DELTA[:,0]
    MOM = numpy.sum(mom)

    print("FX=",FX)
    print("FY=",FY)
    print("MOM=",MOM)

    
    if True:
        pylab.figure()
        pylab.plot(prob[:,0],prob[:,1],'x')
        pylab.plot(NODES[:,0],NODES[:,1],'.')
        pylab.xlabel('$x$')
        pylab.ylabel('$y$')
        pylab.axis('equal')
        pylab.axis([pref[0]-4,pref[0]+4,-3.,+3.0])
        pylab.grid()
        pylab.title('geometry vertices and perturbed collocation points')
        pylab.savefig( 'perturbedGEO%03d.png' % (caseno,))

        pylab.figure()
        pylab.plot(prob[:,0],sigma,'-+')
        pylab.xlabel('$x$')
        pylab.ylabel(r'$\sigma$')
        pylab.grid()
        pylab.axis([pref[0]-4,pref[0]+4,-60,60])
        pylab.savefig('sigma%03d.png'% (caseno,))

        pylab.figure()
        pylab.plot(prob[:,0],sigmad,'-+')
        pylab.xlabel('$x$')
        pylab.ylabel(r'$d\sigma/dt$')
        pylab.grid()
        pylab.axis([pref[0]-4,pref[0]+4,-200,200])
        pylab.savefig('dsigma%03d.png' % (caseno,) )

        pylab.figure()
        PX=prob[:,0]-pref[0]
        PY=prob[:,1]-pref[1]
        CP_analytic = 1-4.0*PY**2/(PX**2+PY**2)
        pylab.plot(prob[:,0],Cp,'-ob',alpha=0.4,ms=10,mec='b'  )
        #pylab.plot(PX,CP_analytic,'-o',,alpha=0.4,ms=10  ) # uncomment for circle geometry
        pylab.xlabel('$x$')
        pylab.ylabel('$C_p$')
        pylab.grid()
        pylab.axis([pref[0]-4,pref[0]+4,-6.,+6.0])
        pylab.savefig('Cp_x%03d.png' % (caseno,) )

        pylab.figure()
        pylab.plot(prob[:,0],prob[:,1],'-x')
        pylab.quiver(prob[:,0],prob[:,1],-Cp*NVAL[:,0],-Cp*NVAL[:,1])
        pylab.xlabel('$x$')
        pylab.ylabel('$y$')
        pylab.grid()
        pylab.axis('equal')
        pylab.axis([pref[0]-4,pref[0]+4,-3.,+3.0])
        pylab.savefig('Cp_vector%03d.png'  % (caseno,))


    ##    pylab.figure()
    ##    pylab.pcolor(A)
    ##    pylab.title('matrix $A$')
    ##    pylab.savefig('matrixA%03d.png' % (caseno,))

    ##    pylab.figure()
    ##    pylab.plot(b,'-+')
    ##    pylab.title('vector $b$')
    ##    pylab.savefig('vectorb%03d.png' % (caseno,))

        pylab.figure()
        pylab.plot(prob[:,0],prob[:,1],'xb',mec='b',ms=2)
        pylab.plot(NODES[:,0],NODES[:,1],'.-',alpha=0.45)
        if False:
            pylab.quiver(prob[:,0],prob[:,1],vel[:,0],vel[:,1],scale=None,width=0.008,headlength=3,headaxislength=2.,headwidth=2,color=(0,0,1,0.5),linewidths=(1,),edgecolors=((0,1,0),))
            pylab.quiver(prob[:,0],prob[:,1],dprob[:,0],dprob[:,1],scale=None,width=0.008,headlength=3,headaxislength=2.,headwidth=2,color=(0.5,0.5,0.5,0.5),linewidths=(1,),edgecolors=((1,1,0),))
        else:
            if False:
                pylab.quiver(prob[:,0],prob[:,1],vel[:,0],vel[:,1],color=(0,0,1,0.5),edgecolors=((0,1,0),))
                pylab.quiver(prob[:,0],prob[:,1],dprob[:,0],dprob[:,1],color=(0.5,0.5,0.5,0.5),edgecolors=((1,1,0),))
            else:
                count = prob.shape[0]
                combinedPOS = numpy.vstack((prob,prob))
                combinedVEL = numpy.vstack((vel,dprob))
                col1,col2 = (1,0.25,0.25,0.65),(0,1,1,0.365)
                edgecolor1, edgecolor2 =(0,1,0),(1,1,0)
                colors1 = list((col1,)*count)
                colors2 = list((col2,)*count)
                colors = list(colors1)
                colors.extend(colors2)
                pylab.quiver(combinedPOS[:,0],combinedPOS[:,1],
                             combinedVEL[:,0],combinedVEL[:,1],
                             color=colors)

        TIME = numpy.linspace(0,1.3,54)
        pylab.plot(X0+V0*TIME+0.5*A0*TIME**2,H*numpy.sin(omega*TIME))
        time = numpy.array([time])
        pylab.plot(X0+V0*time+0.5*A0*time**2,H*numpy.sin(omega*time),'or')

        #pylab.title('induced velocity at surface')
        pylab.axis('equal')
        pylab.axis([-3.,10.0,-3.,+3.0])
        #pylab.axis([-3,3,-3,3])
        pylab.savefig('velocity%03d.png' % (caseno,) )   # ,dpi=600
 
        if True:
            # (casename,caseno,GEO,dGEO,sigma,dsigma,fInduced,ele,elesub,nsigmaperel,nnodeperel):
            easymesh.genEasymesh([numpy.flipud(prob)],[-15.,15.],[-5.,5.],0.3,0.5)
            easymesh.renderOnEasymesh("easymesh",caseno,NODES,dNODES,sigma,sigmad,finfluence,connect,iloader,1,2)

        pylab.close('all')
        return FX,FY,MOM            

if False:
    FX,FY,MOM = solve(time,999)
else:
    with open('forcemoment.dat','w') as fid:
        for i in range(30):
            FX,FY,MOM = solve(i/30.,i)
            fid.write(("%10.5f %10.5f %10.5f\n") % (FX,FY,MOM))

"""
sourcepanel_d - Function signature:
  vel,veld,phi,phid = sourcepanel_d(g,gd,sigma,sigmad,p,pd,[ng,nsigma])
Required arguments:
  g : input rank-2 array('d') with bounds (ng,2)
  gd : input rank-2 array('d') with bounds (ng,2)
  sigma : input rank-1 array('d') with bounds (nsigma)
  sigmad : input rank-1 array('d') with bounds (nsigma)
  p : input rank-1 array('d') with bounds (2)
  pd : input rank-1 array('d') with bounds (2)
Optional arguments:
  ng := shape(g,0) input int
  nsigma := len(sigma) input int
Return objects:
  vel : rank-1 array('d') with bounds (2)
  veld : rank-1 array('d') with bounds (2)
  phi : float
  phid : float

  def finfluence_d(gloader,gloaderd,panelsigma,panelsigmad,oscolloc,oscollocd,[nnodeperloader,nsigmaperloader]): return indvel,indveld,indphi,indphid
  Required arguments:
    gloader : input rank-2 array('d') with bounds (nnodeperloader,2)
    gloaderd : input rank-2 array('d') with bounds (nnodeperloader,2)
    panelsigma : input rank-1 array('d') with bounds (nsigmaperloader)
    panelsigmad : input rank-1 array('d') with bounds (nsigmaperloader)
    oscolloc : input rank-1 array('d') with bounds (2)
    oscollocd : input rank-1 array('d') with bounds (2)
  Optional arguments:
    nnodeperloader := shape(gloader,0) input int
    nsigmaperloader := len(panelsigma) input int
  Return objects:
    indvel : rank-1 array('d') with bounds (2)
    indveld : rank-1 array('d') with bounds (2)
    indphi : rank-1 array('d') with bounds (2)
    indphid : rank-1 array('d') with bounds (2)

"""
