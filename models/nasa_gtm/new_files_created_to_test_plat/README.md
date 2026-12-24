# NASA GTM test models for plat

These files trim and linearize NASA's Generic Transport Model (GTM), a 5.5% scale model of a transport aircraft, to test plat. They need MATLAB with Simulink and the Control System Toolbox.

NASA's model is in `../GTM_DesignSim`, a link (git submodule) to [nasa/GTM_DesignSim](https://github.com/nasa/GTM_DesignSim) fixed at commit `9717143`. `setup_gtm` downloads it when it is missing, which needs git and an internet connection. To download it by hand, run `git submodule update --init` in the plat folder.

## Use

In MATLAB, go to this folder and type any of these:

- `setup_gtm`, then `example1`: opens the trimmed model and runs NASA's first example;
- `plot_envelopes`: draws the weight and CG envelope, with the numbers of the load cases, and the altitude and speed envelope;
- `run create_linear_models/linearization_batch`: writes one `.mat` file for each point of the grid into `linear_models`. Git ignores these files.

`setup_gtm` opens a temporary copy of the model and adds it to MATLAB's search path. MATLAB stays in this folder, and NASA's files are not changed. Before you run `setup_gtm` or `linearization_batch` again, close the model with `bdclose('gtm_design')`.

The models are valid only in flight with the landing gear up.

## Change log

`gtm_design_plat.slx`, `linmodel.m` and `example1.m` come from NASA's GTM_DesignSim (LAR-17625-1). The changes below are a Modification, derived from Original Software provided by NASA, made by materodr on 2026-12-24.

- `gtm_design_plat.slx`, from `gtm_design.slx`:
  - the `gear_sfcn` block, which has no Apple silicon build, is replaced by zero force, moment and contact;
  - a new output, Surface Output, has the positions of the 17 control surfaces and of the 2 throttles;
  - saved in the format of MATLAB R2026b.
- `linmodel.m`:
  - the call that reads the sizes of the model is written as MATLAB R2026b needs it;
  - the linear models also have the positions of the surfaces and throttles as outputs.
- `example1.m`: unchanged.
- `setup_gtm.m`, `plot_envelopes.m` and the files of `create_linear_models` are new.

## License

NASA's software and its modifications are under the NASA Open Source Agreement 1.3, in `LicenseAgreement.pdf`.

Copyright 2009 United States Government as represented by the Administrator of the National and Aeronautics and Space Administration. No copyright is claimed in the United States under Title 17, U.S. Code. All Other Rights Reserved.

NASA does not endorse plat or these changes.
