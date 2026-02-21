import React from 'react';
import { Compass } from './Compass';
import { Altimeter } from './Altimeter';
import { ArtificialHorizon } from './ArtificialHorizon';
import { Card } from '../../components/Card';

export const TelemetryPanel = ({ data }) => (
    <div className="flex flex-col gap-4 h-full min-h-0">

        {/* Top Row: Compass (Prominent) */}
        <Card title="Compass" className="flex-shrink-0 flex items-center justify-center">
            <Compass heading={data.heading} />
        </Card>

        {/* Bottom Row: Horizon & Altimeter side-by-side */}
        <div className="grid grid-cols-2 gap-4 flex-grow min-h-0">

            {/* min-h-0 here ensures cards squish instead of cutting off */}
            <Card title="Artificial Horizon" className="col-span-1 flex justify-center items-center min-h-0">
                <ArtificialHorizon pitch={data.pitch} roll={data.roll} />
            </Card>

            <Card title="Altimeter" className="col-span-1 flex justify-center items-center min-h-0">
                <Altimeter altitude={data.altitude} />
            </Card>

        </div>

    </div>
);