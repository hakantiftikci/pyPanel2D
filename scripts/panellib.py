import numpy

ARRAY = lambda x : numpy.array(x, numpy.float64)
ZEROS = lambda size : numpy.zeros(size, numpy.float64)
ONES = lambda size : numpy.ones(size, numpy.float64)
DOT = numpy.dot
CRS = numpy.cross
Id2 = numpy.eye(2, 2, 0, numpy.float64)
Id3 = numpy.eye(3, 3, 0, numpy.float64)


# ___________________________________________________
"""
linegeo_d_d - Function signature:
  length,lengthd,lengthdd,point,pointd,pointdd,tangent,tangentd,tangentdd,normal,normald,normaldd = linegeo_d_d(v,vd0,vd,vdd,t,td0,td,tdd,[nv])
Required arguments:
  v : input rank-2 array('d') with bounds (nv,2)
  vd0 : input rank-2 array('d') with bounds (nv,2)
  vd : input rank-2 array('d') with bounds (nv,2)
  vdd : input rank-2 array('d') with bounds (nv,2)
  t : input float
  td0 : input float
  td : input float
  tdd : input float
Optional arguments:
  nv := shape(v,0) input int
Return objects:
  length : float
  lengthd : float
  lengthdd : float
  point : rank-1 array('d') with bounds (2)
  pointd : rank-1 array('d') with bounds (2)
  pointdd : rank-1 array('d') with bounds (2)
  tangent : rank-1 array('d') with bounds (2)
  tangentd : rank-1 array('d') with bounds (2)
  tangentdd : rank-1 array('d') with bounds (2)
  normal : rank-1 array('d') with bounds (2)
  normald : rank-1 array('d') with bounds (2)
  normaldd : rank-1 array('d') with bounds (2)
"""

def compactGeometry(v,vd,vdd,t,td,tdd,geofun):
    """
    computes panel geometry from geometry vectors and their rates
    """
    l,ld,ldd, \
    point,pointd,pointdd, \
    tangent,tangentd,tangentdd, \
    normal,normald,normaldd = geofun(v,vd,vd,vdd,t,td,td,tdd)
    
    return ((l,ld,ldd),
            (point,pointd,pointdd),
            (tangent,tangentd,tangentdd),
            (normal,normald,normaldd))

def panelsGeometry(NODES,dNODES,ddNODES,CONNECT,INDICES,T,DT,DDT,geofun):
    """
    computes above for all panels
    """
    N = len(INDICES)
    LVAL = ZEROS((N,))
    PVAL = ZEROS((N,2))
    dPVAL = ZEROS((N,2))
    ddPVAL = ZEROS((N,2))

    TVAL = ZEROS((N,2))
    dTVAL = ZEROS((N,2))
    ddTVAL = ZEROS((N,2))

    NVAL = ZEROS((N,2))
    dNVAL = ZEROS((N,2))
    ddNVAL = ZEROS((N,2))
    
    for i in range(N):
        eindex = INDICES[i]-1 # (-1) for zero-based indices
        ele = CONNECT[eindex]-1 # EINDX[i]th row of ELE ... (-1) for zero-based indices
        G = NODES[ele,:]
        dG = dNODES[ele,:]
        ddG = ddNODES[ele,:]
        # get result as collections
        LEN,PNT,TNG,NOR = compactGeometry(G,dG,ddG,T,DT,DDT,geofun)

        LVAL[i] = LEN[0]

        PVAL[i,:] = PNT[0]
        dPVAL[i,:] = PNT[1]
        ddPVAL[i,:] = PNT[2]

        TVAL[i,:] = TNG[0]
        dTVAL[i,:] = TNG[1]
        ddTVAL[i,:] = TNG[2]

        NVAL[i,:] = NOR[0]
        dNVAL[i,:] = NOR[1]
        ddNVAL[i,:] = NOR[2]
        

    return PVAL,dPVAL,ddPVAL,TVAL,dTVAL,ddTVAL,NVAL,dNVAL,ddNVAL,LVAL

def computeNodeVelocities(C,pref,vref,aref,omega,alpha,gref,glocal,dglocal=None,ddglocal=None):
    """
    computes kinematics in fixed frame from those in local frame
    C       :   3x3 frame matrix (DCM)
    pref    :   position of reference point
    vref    :   velocity of reference point
    aref    :   acceleration of reference point
    omega   :   angular velocity of frame (C)
    alpha   :   angular acceleration of frame (C)
    gref    :   location of reference point in local frame (this is constant throughout)
    glocal  :   geometry points in moving frame g = pref + C*glocal
    dglocal :   velocity of geometry points in moving frame d(glocal)/dt
    ddglocal:   acceleration of geometry points in moving frame d^2(glocal)/dt^2    
    """

    if dglocal is None:
        dglocal = 0.0 * glocal
    if ddglocal is None:
        ddglocal = 0.0 * glocal
    
    g = ZEROS( glocal.shape )
    dg = ZEROS( dglocal.shape )
    ddg = ZEROS( ddglocal.shape )
    for i in range(g.shape[0]):
        gl = glocal[i]-gref
        dgl = dglocal[i]
        ddgl = ddglocal[i]
        g[i] = pref + DOT(C,gl)
        dg[i] = vref + DOT(C, dgl + CRS(omega, gl))
        ddg[i] = aref + DOT(C, ddgl + 2.0*CRS(omega,dgl) + CRS(alpha,gl) + CRS(omega, CRS(omega, gl)))

    return (g,dg,ddg)


def skew(c):
    " skew symmetric matrix of vector c"
    return numpy.array([[0,-c[2],c[1]],[c[2],0,-c[0]],[-c[1],c[0],0.0]], numpy.float64)

def angleAxis(angle,axis):
    # computes DCM for angle-axis
    return Id3*numpy.cos(angle)+(1-numpy.cos(angle))*numpy.outer(axis,axis)+numpy.sin(angle)*skew(axis)

def XZ2XYZ(xz):
    # maps to 3D without changing
    result = ZEROS((xz.shape[0],3))
    result[:,0] = xz[:,0]
    result[:,2] = xz[:,1]
    return result

def XYZ2XZ(xyz):
    # extracts X-Z coordinates from X-Y-Z 
    return xyz[:,[0,2]]

def Euler321(r,p,y):
    # Euler Roll-Pitch-Yaw DCM
    return DOT(DOT(angleAxis(r,[1,0,0]),angleAxis(p,[0,1,0])),angleAxis(y,[0,0,1]))

def linearMotion(t,X0,V0,A0,Omega,Alpha):
    pref = ARRAY([0.5*A0*t**2+V0*t+X0,0.0,0.0])
    vref = ARRAY([A0*t+V0,0.0,0.0])
    aref = ARRAY([A0,0.0,0.0])
    theta = 0
    omega = ARRAY([0.0, Omega0+0.5*Alpha0*t**2, 0.0])
    alpha = ARRAY([0.0, Omega0, 0.0])

    return pref,vref,aref,theta,omega,alpha

def oscillatingMotion(t,X0,V0,A0,H,omega,K,L,Omega):
    cg2 = [0,0,0,0,0,0]
    cg0 = [0,0,0]
    t2 = t * t
    t6 = omega * t
    t7 = numpy.sin(t6)
    t8 = H * t7
    t11 = numpy.cos(t6)
    t14 = omega * omega
    cg2[0] = X0 + V0 * t + A0 * t2 / 0.2e1
    cg2[1] = t8
    cg2[2] = V0 + A0 * t
    cg2[3] = H * t11 * omega
    cg2[4] = A0
    cg2[5] = -t8 * t14

    t1 = omega * t;
    t2 = numpy.cos(t1);
    t3 = H * t2;
    t5 = A0 * t;
    t7 = numpy.arctan2(t3 * omega, V0 + t5);
    t8 = Omega * t;
    t9 = numpy.sin(t8);
    t10 = L * t9;
    t12 = omega * omega;
    t13 = H * t12;
    t14 = numpy.sin(t1);
    t22 = numpy.cos(t8);
    t23 = L * t22;
    t24 = V0 * V0;
    t27 = t23 * Omega;
    t29 = V0 * A0 * t;
    t32 = A0 * A0;
    t34 = t * t;
    t37 = H * H;
    t38 = t2 * t2;
    t40 = t37 * t38 * t12;
    t44 = t32 * t34;
    t48 = Omega * Omega;
    t49 = t24 * t24;
    t52 = t37 * H;
    t53 = t12 * t12;
    t55 = t52 * t53 * omega;
    t56 = t38 * t2;
    t60 = H * t12 * omega;
    t61 = t24 * V0;
    t64 = t10 * t48;
    t65 = t37 * t37;
    t66 = t38 * t38;
    t68 = t65 * t66 * t53;
    t71 = V0 * t32;
    t75 = t32 * A0;
    t84 = t60 * t2;
    t93 = t34 * t;
    t99 = t10 * t48 * t49 + t55 * t56 * V0 - t60 * t2 * t61 + t64 * t68 + 0.4e1 * t13 * t14 * t71 * t + 0.2e1 * t13 * t14 * t75 * t34 + 0.2e1 * t13 * t14 * t24 * A0 - 0.3e1 * t84 * t24 * A0 * t - 0.3e1 * t84 * t71 * t34 - t60 * t2 * t75 * t93 + t55 * t56 * A0 * t;
    t101 = t61 * A0 * t;
    t105 = t24 * t32 * t34;
    t109 = t38 * t12;
    t110 = t24 * t37 * t109;
    t114 = V0 * t75 * t93;
    t122 = t32 * t32;
    t124 = t34 * t34;
    t152 = 0.4e1 * t64 * t101 + 0.6e1 * t64 * t105 + 0.2e1 * t64 * t110 + 0.4e1 * t64 * t114 + 0.4e1 * t10 * t48 * V0 * t5 * t40 + t10 * t48 * t122 * t124 + 0.2e1 * t10 * t48 * t32 * t34 * t37 * t109 - 0.2e1 * t55 * V0 * t2 - 0.2e1 * t55 * t5 * t2 + 0.2e1 * t3 * omega * t32 * V0 + 0.2e1 * t3 * omega * t75 * t - 0.2e1 * t52 * t38 * t53 * A0 * t14;
    cg0[0] = -t7 + K + t10;
    cg0[1] = (t13 * t14 * V0 + t13 * t14 * A0 * t + t3 * omega * A0 + t23 * Omega * t24 + 0.2e1 * t27 * t29 + t23 * Omega * t32 * t34 + t27 * t40) / (t24 + 0.2e1 * t29 + t44 + t40);
    cg0[2] = -(t99 + t152) / (t49 + 0.4e1 * t101 + 0.6e1 * t105 + 0.2e1 * t110 + 0.4e1 * t114 + 0.4e1 * t29 * t40 + t122 * t124 + 0.2e1 * t44 * t40 + t68);

    print("_"*30)
    print("cg2", cg2)
    pref = ARRAY([cg2[0],0.0,cg2[1]])
    vref = ARRAY([cg2[2],0.0,cg2[3]])
    aref = ARRAY([cg2[4],0.0,cg2[5]])
    theta = cg0[0]
    omega = ARRAY([0.0,cg0[1],0.0])
    alpha = ARRAY([0.0,cg0[2],0.0])

    return pref,vref,aref,theta,omega,alpha

class body2D:
    def __init__(self):
        # kinematics in local frame
        self.nodes = nodes
        self.dnodes = dnodes
        self.ddnodes = ddnodes
        # motion of body (frame)
        self.O = origin
        self.V = V  # velocity of O
        self.A = A  # acceleration of O
        self.theta = theta
        self.omega = omega
        self.alpha = alpha

        # geometry(blending) and influence(induced velocity&potential)
        self.fgeometry = fgeometry
        self.finfluence = finfluence
        self.tload = 0.5
        self.dtload = 0.0

        self.nnodesperpanel = nnodesperpanel
        self.nsigmaperpanel = nsigmaperpanel

        self.connect = None

        
    def assembleWith(self, anotherBody):
        a,ad,b,bd = genass2d.assgen_d(
            nodes,nodesd,dnodes,dnodesd,
            connect,nnodeperloader,nnodeperloaded,
            iloaded,iloader,
            tloaded,dtloaded,
            sigma,sigmad,
            fgeometry_d,
            finfluence_d,
            perturbtan,perturbnor)
        
        
