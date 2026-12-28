/*---------------------------------------------------------------------------*\
  electroThermalFoam  (OpenFOAM v2412 application, T1004625 sim/openfoam)

  Steady coupled DC-conduction + heat-conduction in a layered PCB solid.

  Electric, once per power net n (cell fields written by scripts/build_case.py):
      div( sigma_n(T) grad V_n ) + Isrc_n - Gpin_n V_n = 0
      sigma_n(T) = sigma20_n / (1 + alphaCu (T - 293.15 K))
      Joule heat per face  p_f = sigma_f |Sf| / d * (V_N - V_P)^2, half to each cell.
  Thermal:
      div( k grad T ) + Q + Qj - G1 (T - T1) - G2 (T - T2) - Rr (T^4 - Tenc^4) = 0
      G1: conductive sinks (screw bosses, gap-pad pedestals) to the plate at T1
      G2: gas film to T2 (ZERO in every vacuum case; Earth-lab cases only)
      Rr: grey-body surface radiation to the enclosure at Tenc (Newton-linearised)

  Conductivities are orthotropic per cell (kxy/kz, sigxy/sigz). The thermal face value
  is the exact series (distance-weighted harmonic) form, taken from kz for faces whose
  normal is z and from kxy otherwise. The electric face value is series through the
  thickness and arithmetic in the plane (sub-cell traces; see sigmaInPlaneArithmetic). OpenFOAM's stock 'harmonic' scheme weights 1/k linearly
  with the opposite distances and is wrong for the 18 um / 400 um cell pairs here.
  All outer boundaries are adiabatic (zeroGradient): every heat path is an explicit,
  audited volumetric term, so the energy balance is printed per path.
\*---------------------------------------------------------------------------*/
#include "fvCFD.H"

static tmp<surfaceScalarField> faceSeries
(
    const fvMesh& mesh, const volScalarField& kxy, const volScalarField& kz, const word& name,
    const bool arithInPlane = false
)
{
    tmp<surfaceScalarField> tkf
    (
        new surfaceScalarField
        (
            IOobject(name, mesh.time().timeName(), mesh, IOobject::NO_READ, IOobject::NO_WRITE),
            mesh, dimensionedScalar(kxy.dimensions(), Zero)
        )
    );
    surfaceScalarField& kf = tkf.ref();
    const surfaceScalarField& w = mesh.weights();      // owner weight = |f->N| / |P->N|
    const labelUList& own = mesh.owner();
    const labelUList& nei = mesh.neighbour();
    const surfaceVectorField& Sf = mesh.Sf();
    const surfaceScalarField& magSf = mesh.magSf();
    forAll(kf, f)
    {
        const bool zf = mag(Sf[f].z()) > 0.5*magSf[f];
        const scalar kP = zf ? kz[own[f]] : kxy[own[f]];
        const scalar kN = zf ? kz[nei[f]] : kxy[nei[f]];
        kf[f] = (arithInPlane && !zf) ? w[f]*kP + (1.0 - w[f])*kN : 1.0/((1.0 - w[f])/kP + w[f]/kN);
    }
    forAll(kf.boundaryField(), p)
    {
        kf.boundaryFieldRef()[p] = kxy.boundaryField()[p];
    }
    return tkf;
}

int main(int argc, char *argv[])
{
    argList::addNote("Steady DC-conduction + heat-conduction (orthotropic per cell) for a layered PCB");
    #include "setRootCase.H"
    #include "createTime.H"
    #include "createMesh.H"

    IOdictionary etDict
    (
        IOobject("electroThermalDict", runTime.constant(), mesh, IOobject::MUST_READ, IOobject::NO_WRITE)
    );
    const dimensionedScalar T1("T1", dimTemperature, etDict);
    const dimensionedScalar T2("T2", dimTemperature, etDict);
    const dimensionedScalar Tenc("Tenc", dimTemperature, etDict);
    const scalar alphaCu = etDict.getOrDefault<scalar>("alphaCu", 0.00393);
    const label nOuter = etDict.getOrDefault<label>("nOuter", 2);
    const label nRad = etDict.getOrDefault<label>("nRad", 8);
    const wordList nets(etDict.getOrDefault<wordList>("nets", wordList()));
    const dimensionedScalar Tref("Tref", dimTemperature, 293.15);
    // In-plane face value of the copper-fraction conductivity. 'true' (default): arithmetic mean, which is exact for a
    // trace narrower than a cell at any angle (verify.py E1-E3); 'false': series form, exact only for resolved copper.
    const bool sigmaArith = etDict.getOrDefault<bool>("sigmaInPlaneArithmetic", true);

    const word t0(runTime.timeName());                 // input fields live in the start-time directory
    auto rd = [&](const word& n)
    {
        return volScalarField(IOobject(n, t0, mesh, IOobject::MUST_READ, IOobject::NO_WRITE), mesh);
    };
    volScalarField T(IOobject("T", runTime.timeName(), mesh, IOobject::MUST_READ, IOobject::AUTO_WRITE), mesh);
    volScalarField kxy(rd("kxy")), kz(rd("kz")), Q(rd("Q")), G1(rd("G1")), G2(rd("G2")), Rr(rd("Rr"));
    volScalarField Qj
    (
        IOobject("Qj", runTime.timeName(), mesh, IOobject::NO_READ, IOobject::AUTO_WRITE),
        mesh, dimensionedScalar(Q.dimensions(), Zero)
    );
    const surfaceScalarField kf(faceSeries(mesh, kxy, kz, "kf"));
    const scalarField& V = mesh.V();
    const labelUList& own = mesh.owner();
    const labelUList& nei = mesh.neighbour();

    runTime++;
    for (label outer = 0; outer < nOuter; ++outer)
    {
        Info<< nl << "=== outer " << outer << " ===" << endl;
        // ---------------- electric: one DC solve per net, copper at the current T
        Qj.primitiveFieldRef() = 0;
        forAll(nets, ni)
        {
            const word& n = nets[ni];
            volScalarField sxy(rd("sigxy_" + n)), sz(rd("sigz_" + n)), Is(rd("Isrc_" + n)), Gp(rd("Gpin_" + n));
            const volScalarField fT(1.0/(1.0 + alphaCu*(T - Tref)/dimensionedScalar(dimTemperature, 1.0)));
            sxy *= fT; sz *= fT;
            const surfaceScalarField sf(faceSeries(mesh, sxy, sz, "sf", sigmaArith));
            volScalarField Vn
            (
                IOobject("V_" + n, runTime.timeName(), mesh, IOobject::NO_READ, IOobject::AUTO_WRITE),
                mesh, dimensionedScalar(dimensionSet(1, 2, -3, 0, 0, -1, 0), Zero), "zeroGradient"
            );
            fvScalarMatrix VEqn(fvm::laplacian(sf, Vn, "laplacian(sigma,V)") + Is - fvm::Sp(Gp, Vn));
            VEqn.solve(mesh.solverDict("V"));
            const surfaceScalarField& dc = mesh.deltaCoeffs();
            const surfaceScalarField& magSf = mesh.magSf();
            scalar pj = 0;
            scalarField& qj = Qj.primitiveFieldRef();
            forAll(own, f)
            {
                const scalar dv = Vn[nei[f]] - Vn[own[f]];
                const scalar p = sf[f]*magSf[f]*dc[f]*dv*dv;
                qj[own[f]] += 0.5*p/V[own[f]];
                qj[nei[f]] += 0.5*p/V[nei[f]];
                pj += p;
            }
            scalar iin = 0, iout = 0, ipin = 0;
            forAll(V, c)
            {
                const scalar i = Is[c]*V[c];
                (i > 0 ? iin : iout) += i;
                ipin += Gp[c]*Vn[c]*V[c];
            }
            Info<< "NET " << n << " outer " << outer << " joule_W " << pj << " I_src_A " << iin << " I_sink_A " << iout
                << " I_pin_A " << ipin << " Vmin " << gMin(Vn.primitiveField()) << " Vmax " << gMax(Vn.primitiveField()) << endl;
            if (outer == nOuter - 1) Vn.write();
        }

        // ---------------- thermal: Newton on the radiation term
        for (label it = 0; it < nRad; ++it)
        {
            const volScalarField T0("T0", T);
            fvScalarMatrix TEqn
            (
                fvm::laplacian(kf, T, "laplacian(k,T)") + Q + Qj
              - fvm::Sp(G1 + G2 + 4.0*Rr*pow3(T0), T) + G1*T1 + G2*T2 + Rr*(3.0*pow4(T0) + pow4(Tenc))
            );
            TEqn.solve(mesh.solverDict("T"));
            const scalar dT = gMax(mag(T.primitiveField() - T0.primitiveField()));
            Info<< "THERMAL outer " << outer << " newton " << it << " max|dT| " << dT << endl;
            if (dT < 1e-5) break;
        }
        scalar pin = 0, pjoule = 0, p1 = 0, p2 = 0, pr = 0;
        const scalar te = Tenc.value();
        forAll(V, c)
        {
            pin += Q[c]*V[c]; pjoule += Qj[c]*V[c];
            p1 += G1[c]*(T[c] - T1.value())*V[c];
            p2 += G2[c]*(T[c] - T2.value())*V[c];
            pr += Rr[c]*(pow4(T[c]) - pow4(te))*V[c];
        }
        Info<< "ENERGY outer " << outer << " Q_parts_W " << pin << " Q_joule_W " << pjoule << " out_plate_W " << p1
            << " out_gas_W " << p2 << " out_rad_W " << pr << " closure " << (p1 + p2 + pr)/(pin + pjoule) - 1.0
            << " Tmax_K " << gMax(T.primitiveField()) << " Tmin_K " << gMin(T.primitiveField()) << endl;
    }
    T.write(); Qj.write();
    Info<< "End" << nl << endl;
    return 0;
}
